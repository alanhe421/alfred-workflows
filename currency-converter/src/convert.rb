# frozen_string_literal: true
require 'json'
require 'bigdecimal'
require 'date'
require 'fileutils'
require 'tempfile'

module Currency
  CODES = %w[AUD BRL CAD CHF CNY CZK DKK EUR GBP HKD HUF IDR ILS INR ISK JPY KRW MXN MYR NOK NZD PHP PLN RON SEK SGD THB TRY USD ZAR].freeze
  DEFAULTS = %w[CNY USD HKD JPY EUR GBP SGD].freeze
  URL = 'https://api.frankfurter.dev/v2/rates?base=EUR&providers=ECB'
  QUERY = /\A(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?[ ]*([a-z]{3})(?:[ ]*to[ ]*([a-z]{0,3}))?[ ]*\z/i
  TTL = 6 * 3600

  module_function

  def parse(query, favorites)
    return if query.bytesize > 96
    match = QUERY.match(query)
    return unless match
    integer, fraction, source, prefix = match.captures
    source = source.upcase
    return unless CODES.include?(source)
    return if prefix == ''
    order = favorites.upcase.split(/[\s,]+/).uniq & CODES
    order = DEFAULTS if order.empty?
    targets = if prefix && !prefix.empty?
                (order | CODES).select { |code| code.start_with?(prefix.upcase) }
              else
                order
              end
    targets = targets - [source] unless prefix.to_s.upcase == source
    return if targets.empty?
    [integer.delete(',').sub(/\A0+(?=\d)/, '') + fraction.to_s, source, targets]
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
      return [cached, '缓存'] if cached && age(path).between?(0, TTL)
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
      [cached, '离线缓存 · 刷新失败']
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

  def items(query, favorites, dir, &download)
    parsed = parse(query, favorites)
    return [] unless parsed
    amount, source, targets = parsed
    table, status = load_rates(dir, &download)
    unless table
      return [{ title: '暂时无法取得汇率', subtitle: 'Frankfurter / ECB · 无可用缓存，稍后重试', valid: false }]
    end
    date, rates = table
    targets.map do |target|
      rate = rates.fetch(target) / rates.fetch(source)
      result = fixed(Rational(amount) * rate, %w[ISK JPY KRW].include?(target) ? 0 : 2)
      unit = fixed(rate, 10).sub(/0+\z/, '').sub(/\.\z/, '')
      { title: "#{grouped(amount)} #{source} = #{grouped(result)} #{target}",
        subtitle: ["1 #{source} = #{unit} #{target}", date, 'Frankfurter / ECB', status].compact.join(' · '),
        arg: result, valid: true }
    end
  end
end

if __FILE__ == $PROGRAM_NAME
  puts JSON.generate(items: Currency.items(ARGV.fetch(0), ENV.fetch('targets', ''), ENV.fetch('alfred_workflow_cache')) { Currency.fetch })
end
