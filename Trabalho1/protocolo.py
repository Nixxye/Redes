import struct

MAGIC = 0x5544

CRC_POLINOMIO = 0xEDB88320


def _gerar_tabela_crc():
    tabela = []
    for i in range(256):
        c = i
        for _ in range(8):
            if c & 1:
                c = CRC_POLINOMIO ^ (c >> 1)
            else:
                c = c >> 1
        tabela.append(c)
    return tabela


TABELA_CRC = _gerar_tabela_crc()


def crc32(dados):
    c = 0xFFFFFFFF
    for b in dados:
        c = TABELA_CRC[(c ^ b) & 0xFF] ^ (c >> 8)
    return c ^ 0xFFFFFFFF

FORMATO_CABECALHO = "!HBII"
TAM_CABECALHO = struct.calcsize(FORMATO_CABECALHO)

TAM_PAYLOAD = 1024
TAM_DATAGRAMA = TAM_CABECALHO + TAM_PAYLOAD
TAM_BUFFER = 2048

TIMEOUT = 0.3
MAX_TENTATIVAS = 10

REQ_GET = 1
META = 2
DATA = 3
ACK = 4
ERR = 5

FILE_NOT_FOUND = 1
ACCESS_DENIED = 2

MENSAGENS_ERRO = {
    FILE_NOT_FOUND: "arquivo nao encontrado",
    ACCESS_DENIED: "acesso negado",
}

NOMES_ERRO = {
    FILE_NOT_FOUND: "FILE_NOT_FOUND",
    ACCESS_DENIED: "ACCESS_DENIED",
}


class PacoteInvalido(Exception):
    pass


class Cabecalho:
    def __init__(self, tipo, seq):
        self.tipo = tipo
        self.seq = seq


def empacotar(tipo, seq=0, payload=b""):
    cabecalho = struct.pack(FORMATO_CABECALHO, MAGIC, tipo, seq, 0)
    crc = crc32(cabecalho + payload)
    cabecalho = struct.pack(FORMATO_CABECALHO, MAGIC, tipo, seq, crc)
    return cabecalho + payload


def desempacotar(datagrama):
    if len(datagrama) < TAM_CABECALHO:
        raise PacoteInvalido("datagrama menor que o cabecalho")
    magic, tipo, seq, crc = struct.unpack(FORMATO_CABECALHO, datagrama[:TAM_CABECALHO])
    if magic != MAGIC:
        raise PacoteInvalido("magic errado")
    payload = datagrama[TAM_CABECALHO:]
    zerado = struct.pack(FORMATO_CABECALHO, magic, tipo, seq, 0)
    if crc32(zerado + payload) != crc:
        raise PacoteInvalido("CRC invalido")
    return Cabecalho(tipo, seq), payload


FORMATO_META = "!QIH32s"


def montar_meta(tamanho, total, tam_segmento, sha256):
    return struct.pack(FORMATO_META, tamanho, total, tam_segmento, sha256)


def ler_meta(payload):
    return struct.unpack(FORMATO_META, payload)


def montar_erro(codigo):
    return struct.pack("!H", codigo) + MENSAGENS_ERRO.get(codigo, "erro").encode("utf-8")


def ler_erro(payload):
    codigo = struct.unpack("!H", payload[:2])[0]
    return codigo, payload[2:].decode("utf-8", errors="replace")
