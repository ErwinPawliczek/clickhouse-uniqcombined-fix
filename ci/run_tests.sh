#!/bin/bash
# Runs the stateless tests that touch uniqCombined / uniqHLL12 / HyperLogLog against one clickhouse binary and stores
# the outputs. Usage: run_tests.sh <clickhouse binary> <out dir> <ClickHouse source dir> <test list>
# A throwaway server is started with the default programs/server config (it has the test_shard_localhost clusters).
set -u
mkdir -p $2; BIN=$(readlink -f $1); OUT=$(readlink -f $2); SRC=$(readlink -f $3); LIST=$(readlink -f $4)
mkdir -p $OUT; W=$(mktemp -d /tmp/chtest.XXXX); cd $W
cp $SRC/programs/server/config.xml $SRC/programs/server/users.xml .
sed -i "s#/var/lib/clickhouse/#$W/data/#g; s#/var/log/clickhouse-server/#$W/#g" config.xml
sed -i "s#<clickhouse>#<clickhouse><listen_host>127.0.0.1</listen_host><listen_host>127.0.0.2</listen_host><listen_host>127.0.0.3</listen_host><listen_host>127.0.0.4</listen_host><listen_host>127.0.0.5</listen_host><listen_host>127.0.0.6</listen_host><listen_host>127.0.0.7</listen_host><listen_host>127.0.0.8</listen_host><listen_host>127.0.0.9</listen_host><listen_host>127.0.0.10</listen_host>#" config.xml
sed -i "0,/<default>/s#<default>#<default><allow_introspection_functions>1</allow_introspection_functions>#" users.xml
PORT=9000; HPORT=8123
$BIN server -C config.xml -- --tcp_port=$PORT --http_port=$HPORT --path=$W/data/ --logger.log=$W/log --logger.errorlog=$W/err \
  --mysql_port=0 --postgresql_port=0 --interserver_http_port=9009 > /dev/null 2>&1 &
SPID=$!
for i in $(seq 60); do $BIN client --port $PORT -q 'select 1' >/dev/null 2>&1 && break; sleep 1; done
export CLICKHOUSE_BINARY=$BIN CLICKHOUSE_PORT_TCP=$PORT CLICKHOUSE_PORT_HTTP=$HPORT CLICKHOUSE_HOST=127.0.0.1 \
  CLICKHOUSE_CLIENT_BINARY="$BIN client" CLICKHOUSE_LOCAL="$BIN local" CLICKHOUSE_TMP=$W/tmp CLICKHOUSE_TEST_UNIQUE_NAME=t
mkdir -p $W/tmp
while read t; do
  f=$SRC/tests/queries/$t; name=$(basename $t); base=${name%%.*}; db=test_$(echo $base | tr -c 'a-zA-Z0-9_\n' _)
  $BIN client --port $PORT -q "DROP DATABASE IF EXISTS $db; CREATE DATABASE $db" 2>/dev/null
  export CLICKHOUSE_DATABASE=$db CLICKHOUSE_TEST_NAME=$base
  export CLICKHOUSE_CLIENT="$BIN client --port $PORT --database=$db --send_logs_level=fatal"
  case $name in
    *.sql) timeout 900 $BIN client --port $PORT --database=$db -n --send_logs_level=fatal < $f > $OUT/$base.stdout 2> $OUT/$base.stderr ;;
    *.sql.j2) python3 -c "import jinja2,sys;print(jinja2.Template(open(sys.argv[1]).read()).render())" $f > $W/$base.sql
              timeout 900 $BIN client --port $PORT --database=$db -n --send_logs_level=fatal < $W/$base.sql > $OUT/$base.stdout 2> $OUT/$base.stderr ;;
    *.sh) (cd $(dirname $f) && timeout 900 bash $f > $OUT/$base.stdout 2> $OUT/$base.stderr) ;;
  esac
  echo "$base exit=$?"
  $BIN client --port $PORT -q "DROP DATABASE IF EXISTS $db" 2>/dev/null
done < $LIST
kill $SPID; wait $SPID 2>/dev/null; rm -rf $W
