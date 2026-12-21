#!/usr/bin/env bash
# Sube compilar.sh al servidor y lo lanza; con «espera», aguarda a que termine o falle.
export MSYS_NO_PATHCONV=1; A=mapache-build; F=~/.fly/bin/flyctl; D=$(cd "$(dirname "$0")" && pwd)
en() { "$F" ssh console -a $A -q -C "bash -c '$1'" </dev/null 2>/dev/null | tr -d '\r'; }
if [ "$1" != espera ]; then
  B=$(base64 -w0 "$D/compilar.sh")
  L=$(printf '%s\n' 'exec 9>/work/bloqueo; flock -n 9 || exit' 'rm -f /work/fin' 'bash /work/compilar.sh >> /work/registro.log 2>&1 9>&-' 'echo $? > /work/fin' | base64 -w0)
  en "echo $B | base64 -d > /work/compilar.sh; echo $L | base64 -d > /work/lanza.sh"
  # clave de la Navegacion segura (opcional): va al servidor temporal, nunca a git ni al registro
  if [ -s "$D/../claves/safebrowsing.dat" ]; then
    K=$(base64 -w0 "$D/../claves/safebrowsing.dat")
    en "install -d -m 700 /work/home/.zen-keys; echo $K | base64 -d > /work/home/.zen-keys/safebrowsing.dat; chmod 600 /work/home/.zen-keys/safebrowsing.dat; chown -R 1000 /work/home/.zen-keys 2>/dev/null; id -u mapache >/dev/null 2>&1 && chown -R mapache /work/home/.zen-keys; echo clave de Google: subida"
  else echo "sin clave de Google: Mapache no avisara de webs peligrosas"; fi
  en "setsid nohup bash /work/lanza.sh >/dev/null 2>&1 </dev/null & sleep 3; flock -n /work/bloqueo true && echo NO ARRANCA || echo en marcha; tail -n 3 /work/registro.log"
  exit
fi
fallos=0
while :; do
  r=$(en 'cat /work/fin 2>/dev/null || echo sigue')
  case "$r" in sigue*) fallos=0;; [0-9]*) break;; *) fallos=$((fallos+1)); [ $fallos -ge 10 ] && { echo "sin conexion"; "$F" machine list -a $A; exit 2; };; esac
  sleep 20
done
echo "codigo de salida: $r"; en 'grep "^===" /work/registro.log; echo; tail -n 70 /work/registro.log; df -h /work | tail -1'
