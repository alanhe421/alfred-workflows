# frozen_string_literal: true
require 'json'
require 'bigdecimal'
require 'date'
require 'fileutils'
require 'tempfile'

module Currency
  # Spaces are ignored when matching multi-word place names.
  PLACES = {
    'AUD' => %w[AUSTRALIA], 'BRL' => %w[BRAZIL], 'CAD' => %w[CANADA],
    'CHF' => %w[SWITZERLAND LIECHTENSTEIN], 'CNY' => %w[CHINA], 'CZK' => %w[CZECHIA CZECHREPUBLIC],
    'DKK' => %w[DENMARK], 'EUR' => %w[EU EUROPE EUROZONE EUROPEANUNION AUSTRIA BELGIUM BULGARIA
                                    CROATIA CYPRUS ESTONIA FINLAND FRANCE GERMANY GREECE IRELAND
                                    ITALY LATVIA LITHUANIA LUXEMBOURG MALTA NETHERLANDS PORTUGAL
                                    SLOVAKIA SLOVENIA SPAIN],
    'GBP' => %w[UK UNITEDKINGDOM BRITAIN GREATBRITAIN ENGLAND SCOTLAND WALES NORTHERNIRELAND],
    'HKD' => %w[HONGKONG], 'HUF' => %w[HUNGARY], 'IDR' => %w[INDONESIA],
    'ILS' => %w[ISRAEL], 'INR' => %w[INDIA], 'ISK' => %w[ICELAND], 'JPY' => %w[JAPAN],
    'KRW' => %w[SOUTHKOREA KOREA], 'MXN' => %w[MEXICO], 'MYR' => %w[MALAYSIA],
    'NOK' => %w[NORWAY], 'NZD' => %w[NEWZEALAND], 'PHP' => %w[PHILIPPINES],
    'PLN' => %w[POLAND], 'RON' => %w[ROMANIA], 'SEK' => %w[SWEDEN],
    'SGD' => %w[SINGAPORE], 'THB' => %w[THAILAND], 'TRY' => %w[TURKEY TÜRKIYE TURKIYE],
    'USD' => %w[US USA UNITEDSTATES UNITEDSTATESOFAMERICA AMERICA], 'ZAR' => %w[SOUTHAFRICA]
  }.freeze
  CODES = PLACES.keys.freeze
  DISPLAY_ORDER = (%w[CNY USD HKD JPY EUR GBP SGD] | CODES).freeze
  URL = 'https://api.frankfurter.dev/v2/rates?base=EUR&providers=ECB'
  QUERY = /\A(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?[ ]*([a-z]{3})(?:[ ]*to[ ]*([a-zü ]*))?[ ]*\z/i
  TTL = 6 * 3600

  module_function

  def parse(query)
    return if query.bytesize > 96
    match = QUERY.match(query)
    return unless match
    integer, fraction, source, prefix = match.captures
    source = source.upcase
    return unless CODES.include?(source)
    amount = integer.delete(',').sub(/\A0+(?=\d)/, '') + fraction.to_s
    term = prefix.to_s.delete(' ').upcase
    exact = PLACES.find { |code, names| code == term || names.include?(term) }
    return [amount, source, [exact.first]] if exact
    targets = DISPLAY_ORDER.select { |code| code.start_with?(term) }
    if term.length >= 2 || targets.empty?
      targets |= DISPLAY_ORDER.select { |code| PLACES[code].any? { |name| name.start_with?(term) } }
    end
    targets -= [source]
    return if targets.empty?
    [amount, source, targets]
  end

  def snapshot(raw)
    rows = JSON.parse(raw, decimal_class: BigDecimal)
    return unless rows.is_a?(Array) && rows.size.between?(1, 200)
    rates = {}
    date = nil
    rows.each do |row|
      return unless row.is_a?(Hash) && row['base'] == 'EUR'
      code = row['quote']
      next unless CODES.include?(code)
      day = row['date']
      rate = row['rate']
      return unless day.is_a?(String) && /\A\d{4}-\d{2}-\d{2}\z/.match?(day)
      return unless (date.nil? || date == day) && Date.iso8601(day) <= Time.now.utc.to_date
      return unless (rate.is_a?(Integer) || rate.is_a?(BigDecimal)) && rate.between?(Rational(1, 10**8), 10**8)
      return if rates.key?(code)
      date = day
      rates[code] = rate.to_r
    end
    return unless (CODES - rates.keys).empty? && rates['EUR'] == 1
    [date, rates]
  rescue JSON::ParserError, Date::Error, ArgumentError
    nil
  end

  def fetch
    IO.popen(['/usr/bin/curl', '-q', '--fail', '--silent', '--connect-timeout', '2',
              '--max-time', '4', '--max-filesize', '65536', URL], &:read).tap do
      return nil unless $?.success?
    end
  end

  def age(path)
    Time.now - File.mtime(path)
  rescue Errno::ENOENT
    Float::INFINITY
  end

  def load_rates(dir, &download)
    FileUtils.mkdir_p(dir, mode: 0700)
    path = File.join(dir, 'ecb.json')
    lock = File.join(dir, 'refresh.lock')
    File.open(lock, File::RDWR | File::CREAT, 0600) do |file|
      file.flock(File::LOCK_EX)
      cached = File.file?(path) && File.size(path) <= 65536 && snapshot(File.binread(path))
      return [cached, 'Cached'] if cached && age(path).between?(0, TTL)
      failure = File.join(dir, 'refresh-failed')
      unless age(failure).between?(0, 60)
        raw = download.call
        fresh = raw && snapshot(raw)
        if fresh
          Tempfile.create('rates-', dir) do |tmp|
            tmp.write(raw)
            tmp.close
            File.rename(tmp.path, path)
          end
          FileUtils.rm_f(failure)
          return [fresh, nil]
        end
        FileUtils.touch(failure)
      end
      [cached, 'Cached · Refresh failed']
    end
  rescue SystemCallError, IOError
    [nil, nil]
  end

  # Rational arithmetic preserves decimal ties through the cross-rate division.
  def fixed(value, digits)
    units = (value * 10**digits).round
    return units.to_s if digits.zero?
    whole, fraction = units.divmod(10**digits)
    "#{whole}.#{fraction.to_s.rjust(digits, '0')}"
  end

  def grouped(number)
    whole, fraction = number.split('.')
    [whole.reverse.scan(/.{1,3}/).join(',').reverse, fraction].compact.join('.')
  end

  def items(query, dir, &download)
    parsed = parse(query)
    return [] unless parsed
    amount, source, targets = parsed
    table, status = load_rates(dir, &download)
    unless table
      return [{ title: 'Exchange rates unavailable', subtitle: 'Frankfurter / ECB · No cached rates. Try again later.', valid: false }]
    end
    date, rates = table
    targets.map do |target|
      rate = rates.fetch(target) / rates.fetch(source)
      result = fixed(Rational(amount) * rate, %w[ISK JPY KRW].include?(target) ? 0 : 2)
      unit = fixed(rate, 10).sub(/0+\z/, '').sub(/\.\z/, '')
      { title: "#{grouped(amount)} #{source} = #{grouped(result)} #{target}",
        subtitle: ["1 #{source} = #{unit} #{target}", date, 'Frankfurter / ECB', status].compact.join(' · '),
        icon: { path: "flags/#{target}.png" }, arg: "#{result} #{target}", valid: true }
    end
  end
end

if __FILE__ == $PROGRAM_NAME
  puts JSON.generate(items: Currency.items(ARGV.fetch(0), ENV.fetch('alfred_workflow_cache')) { Currency.fetch })
end
