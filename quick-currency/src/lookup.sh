# Alfred passes the matched digit as a constant and the remaining text as argv.
query="$1${2-}"
# Handle ordinary searches and arithmetic without starting Ruby or touching disk caches.
case "$query" in
  *[a-zA-Z][a-zA-Z][a-zA-Z]*) exec /usr/bin/ruby --disable-gems ./convert.rb "$query" ;;
  *) printf '%s\n' '{"items":[]}' ;;
esac
