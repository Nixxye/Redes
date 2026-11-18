import argparse
import hashlib
import logging
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import protocolo as proto
import rede

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s.%(msecs)03d %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("cliente")

ALVO = re.compile(r"^@?(?P<ip>[^:/]+):(?P<porta>\d+)/(?P<arquivo>.+)$")


class SimuladorDePerda:
    def __init__(self, fixos):
        self.pendentes = set(fixos)
        self.descartados = 0

    def deve_descartar(self, seq):
        if seq in self.pendentes:
            self.pendentes.discard(seq)
            self.descartados += 1
            log.info("DESCARTANDO seq=%d (perda simulada)", seq)
            return True
        return False


class Receptor:
    def __init__(self, caminho, tamanho, total, tam_segmento, sha_esperado):
        self.tam_segmento = tam_segmento
        self.total = total
        self.sha_esperado = sha_esperado
        self.recebidos = bytearray(total)
        self.n_recebidos = 0
        self.f = open(caminho, "wb+")
        if tamanho:
            self.f.truncate(tamanho)

    def guardar(self, seq, dados):
        if seq >= self.total or self.recebidos[seq]:
            return
        self.f.seek(seq * self.tam_segmento)
        self.f.write(dados)
        self.recebidos[seq] = 1
        self.n_recebidos += 1

    def completo(self):
        return self.n_recebidos == self.total

    def conferir(self):
        self.f.flush()
        sha = hashlib.sha256()
        self.f.seek(0)
        while True:
            bloco = self.f.read(65536)
            if not bloco:
                break
            sha.update(bloco)
        return sha.digest() == self.sha_esperado

    def fechar(self):
        self.f.close()


def abrir_arquivo(caminho):
    try:
        if sys.platform.startswith("win"):
            os.startfile(str(caminho))
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(caminho)])
        else:
            subprocess.Popen(["xdg-open", str(caminho)])
    except Exception as erro:
        log.warning("nao consegui abrir o arquivo: %s", erro)


def baixar(ip, porta, arquivo, saida, perda, timeout):
    servidor = (ip, porta)
    saida_arquivo = saida / Path(arquivo).name

    sock = rede.SocketUDP(timeout=timeout, buffer_recepcao=rede.BUFFER_RECEPCAO)
    try:
        resposta = rede.pedir_com_retentativa(
            sock, proto.REQ_GET, servidor, [proto.META, proto.ERR],
            payload=arquivo.encode("utf-8"))
        if resposta is None:
            log.error("servidor nao respondeu em %s:%d - ele esta no ar?", ip, porta)
            return False

        cab, payload, sessao = resposta
        if cab.tipo == proto.ERR:
            codigo, mensagem = proto.ler_erro(payload)
            log.error("Erro do servidor: %s (%s)", mensagem, proto.NOMES_ERRO.get(codigo, codigo))
            return False

        tamanho, total, tam_seg, sha = proto.ler_meta(payload)
        log.info("META: %d bytes, %d segmentos de %d B", tamanho, total, tam_seg)

        receptor = Receptor(saida_arquivo, tamanho, total, tam_seg, sha)
        inicio = time.monotonic()
        tentativas = 0
        proximo_log = 0
        try:
            while not receptor.completo():
                try:
                    r = sock.receber(origem_esperada=sessao)
                except TimeoutError:
                    tentativas += 1
                    if tentativas >= proto.MAX_TENTATIVAS:
                        log.error("servidor parou de responder; abortando (%d/%d segmentos)",
                                  receptor.n_recebidos, total)
                        return False
                    continue

                if r is None:
                    continue
                cab, payload, _ = r
                tentativas = 0

                if cab.tipo == proto.DATA:
                    if perda.deve_descartar(cab.seq):
                        continue
                    receptor.guardar(cab.seq, payload)
                    sock.enviar(proto.ACK, sessao, seq=cab.seq)
                    if receptor.n_recebidos >= proximo_log:
                        log.info("recebidos %d/%d", receptor.n_recebidos, total)
                        proximo_log = receptor.n_recebidos + max(total // 10, 1)

            if not receptor.conferir():
                log.error("SHA-256 nao confere - arquivo corrompido apos a montagem")
                return False

            decorrido = time.monotonic() - inicio
            log.info("OK: %s (%d bytes) em %.2fs; SHA-256 confere",
                     saida_arquivo, tamanho, decorrido)
            if perda.descartados:
                log.info("recuperados apos %d descarte(s) simulado(s)", perda.descartados)
            return True
        finally:
            receptor.fechar()
    finally:
        sock.fechar()


def main():
    p = argparse.ArgumentParser(description="cliente UDP de transferencia de arquivos")
    p.add_argument("alvo", help="@IP:PORTA/arquivo, ex: @127.0.0.1:5000/foto.gif")
    p.add_argument("--saida", type=Path, default=Path("./downloads"))
    p.add_argument("--descartar", default="", help="seq a descartar, ex: 3,7")
    p.add_argument("--timeout", type=float, default=proto.TIMEOUT)
    p.add_argument("--abrir", action="store_true", help="abre o arquivo baixado ao terminar")
    args = p.parse_args()

    m = ALVO.match(args.alvo)
    if not m:
        p.error("alvo deve ser @IP:PORTA/arquivo")

    porta = int(m["porta"])
    if not 0 < porta <= 65535:
        p.error("porta invalida")

    fixos = []
    for x in args.descartar.split(","):
        x = x.strip()
        if x:
            fixos.append(int(x))

    args.saida.mkdir(parents=True, exist_ok=True)
    perda = SimuladorDePerda(fixos)

    log.info("servidor %s:%d, arquivo '%s'", m["ip"], porta, m["arquivo"])
    if fixos:
        log.info("vai descartar de proposito os seq: %s", fixos)

    ok = False
    try:
        ok = baixar(m["ip"], porta, m["arquivo"], args.saida, perda, args.timeout)
    except KeyboardInterrupt:
        log.info("interrompido pelo usuario")

    if ok and args.abrir:
        abrir_arquivo(args.saida / Path(m["arquivo"]).name)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
