import argparse
import hashlib
import logging
import math
import threading
from pathlib import Path

import protocolo as proto
import rede

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s.%(msecs)03d [%(threadName)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("servidor")


def resolver(raiz, nome):
    if not nome or "\x00" in nome or ".." in nome or "/" in nome or "\\" in nome or ":" in nome:
        return None, proto.ACCESS_DENIED
    raiz = raiz.resolve()
    caminho = (raiz / nome).resolve()
    if not caminho.is_relative_to(raiz):
        return None, proto.ACCESS_DENIED
    if not caminho.is_file():
        return None, proto.FILE_NOT_FOUND
    return caminho, None


def resumo_arquivo(caminho):
    tamanho = caminho.stat().st_size
    total = math.ceil(tamanho / proto.TAM_PAYLOAD)
    sha = hashlib.sha256()
    f = open(caminho, "rb")
    while True:
        bloco = f.read(65536)
        if not bloco:
            break
        sha.update(bloco)
    f.close()
    return tamanho, total, sha.digest()


def atender(cliente, caminho):
    try:
        tamanho, total, sha = resumo_arquivo(caminho)
        log.info("%s: %d bytes, %d segmentos", caminho.name, tamanho, total)

        sock = rede.SocketUDP(timeout=proto.TIMEOUT)
        f = open(caminho, "rb")
        try:
            sock.enviar(proto.META, cliente,
                        payload=proto.montar_meta(tamanho, total, proto.TAM_PAYLOAD, sha))

            retransmitidos = 0
            for seq in range(total):
                f.seek(seq * proto.TAM_PAYLOAD)
                dados = f.read(proto.TAM_PAYLOAD)
                entregue = False
                tentativa = 0
                while tentativa < proto.MAX_TENTATIVAS:
                    tentativa += 1
                    sock.enviar(proto.DATA, cliente, seq=seq, payload=dados)
                    try:
                        r = sock.receber(cliente)
                    except (TimeoutError, ConnectionResetError):
                        log.info("timeout esperando ACK do seq %d - retransmitindo", seq)
                        retransmitidos += 1
                        continue
                    if r is None:
                        continue
                    cab = r[0]
                    if cab.tipo == proto.ACK and cab.seq == seq:
                        entregue = True
                        break
                if not entregue:
                    log.warning("cliente parou de responder no seq %d", seq)
                    return

            log.info("%s: transferencia concluida (%d retransmitidos)",
                     caminho.name, retransmitidos)
        finally:
            f.close()
            sock.fechar()
    except Exception:
        log.exception("erro na sessao")


def servir(porta, raiz):
    sock = rede.SocketUDP(porta=porta, timeout=1.0)
    try:
        while True:
            try:
                r = sock.receber()
            except TimeoutError:
                continue
            if r is None:
                continue
            cab, payload, origem = r
            if cab.tipo != proto.REQ_GET:
                continue
            nome = payload.decode("utf-8", errors="replace")
            caminho, erro = resolver(raiz, nome)
            if erro is not None:
                sock.enviar(proto.ERR, origem, payload=proto.montar_erro(erro))
                log.warning("recusado (%s): %s pediu '%s'",
                            proto.NOMES_ERRO.get(erro, erro), origem, nome)
                continue
            log.info("aceito: %s pediu '%s'", origem, nome)
            t = threading.Thread(target=atender, args=(origem, caminho))
            t.daemon = True
            t.start()
    finally:
        sock.fechar()


def main():
    p = argparse.ArgumentParser(description="servidor UDP de transferencia de arquivos")
    p.add_argument("--porta", type=int, default=5000)
    p.add_argument("--raiz", type=Path, default=Path("./arquivos"))
    args = p.parse_args()

    if not 1024 < args.porta <= 65535:
        p.error("--porta deve estar entre 1025 e 65535")
    if not args.raiz.is_dir():
        p.error("--raiz nao e um diretorio")

    log.info("raiz servida: %s", args.raiz.resolve())
    log.info("escutando UDP em 0.0.0.0:%d", args.porta)
    try:
        servir(args.porta, args.raiz)
    except KeyboardInterrupt:
        log.info("encerrado pelo usuario")


if __name__ == "__main__":
    main()
