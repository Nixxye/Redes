# Trabalho 1 — Transferência de arquivos confiável sobre UDP

ICSR30 — UTFPR/DAINF — Prof. Mauro Fonseca

Cliente/servidor de transferência de arquivos sobre **UDP puro** (User Datagram Protocol —
transporte sem conexão, que entrega datagramas sem garantir ordem, entrega ou integridade),
em Python, com os mecanismos de confiabilidade (segmentação, numeração, checksum e
retransmissão) implementados na camada de aplicação, no estilo **Stop-and-Wait**.

Usa apenas a biblioteca padrão, e o módulo `socket` diretamente — nenhuma biblioteca
que abstraia UDP.

## Siglas usadas neste documento

| sigla | significado |
|---|---|
| **UDP** | *User Datagram Protocol* — transporte sem conexão; rápido, mas não garante entrega, ordem nem integridade |
| **TCP** | *Transmission Control Protocol* — transporte confiável e ordenado; é o que este trabalho reconstrói à mão sobre UDP |
| **IP** | *Internet Protocol* — a camada abaixo, que endereça e roteia os pacotes |
| **MTU** | *Maximum Transmission Unit* — o maior pacote que a rede transmite de uma vez sem precisar fragmentar (1500 B na Ethernet) |
| **CRC** | *Cyclic Redundancy Check* — verificação de redundância cíclica; detecta corrupção de um segmento |
| **SHA-256** | *Secure Hash Algorithm, 256 bits* — resumo criptográfico que identifica o arquivo inteiro |
| **ACK** | *Acknowledgement* — confirmação de que um bloco chegou correto |
| **TFTP** | *Trivial File Transfer Protocol* — protocolo simples sobre UDP; inspira o modelo de porta efêmera por sessão usado aqui |

## Arquivos

```
protocolo.py    cabeçalho de 11 bytes, tipos de mensagem, CRC32
rede.py         SocketUDP — o único módulo que fala com o SO
servidor.py     escuta, sanitização de path, sessões em thread
cliente.py      requisição, recepção, simulação de perda, ACK
docs/DIAGRAMAS.md  diagramas: fluxo de mensagem, múltiplos clientes, segmentação/ACK
docs/REDES.md   referência da API de sockets em Python
arquivos/       raiz servida pelo servidor  (coloque aqui seus arquivos)
downloads/      saída do cliente            (não versionada)
```

Três camadas: `protocolo.py` só mexe em bytes (não abre socket nenhum); `rede.py` concentra
todas as chamadas ao sistema operacional; `servidor.py` e `cliente.py` têm a lógica de
transferência. Os dois **usam** `SocketUDP` por composição.

---

# Como funciona — o caminho do arquivo

Resumido em uma linha:

```
arquivo no disco (servidor)
   → lido em blocos de 1024 B → embrulhado num datagrama DATA (cabeçalho + CRC)
   → UDP → validado no cliente → escrito no offset pelo nº de sequência → o cliente responde ACK
   → bloco descartado/perdido = sem ACK → o servidor estoura o timer e retransmite
   → recebidos todos os blocos → SHA-256 confere → salvo no disco
```

## Visão geral — a troca de mensagens

```mermaid
sequenceDiagram
    participant C as Cliente
    participant S as Servidor porta 5000
    participant T as Sessao efemera

    C->>S: REQ_GET nome
    Note right of S: resolver() valida o caminho
    S-->>T: cria thread atender()
    T->>C: META (tamanho, total, SHA-256)

    loop cada bloco seq
        T->>C: DATA seq
        Note left of C: receber() valida o CRC<br/>guardar() escreve no offset
        C->>T: ACK seq
    end

    Note over T,C: bloco descartado = sem ACK<br/>servidor estoura o timeout e retransmite
```

Diagramas detalhados em **[docs/DIAGRAMAS.md](docs/DIAGRAMAS.md)**: o caminho da mensagem pelas
funções (ida do `DATA` e volta do `ACK`), o aceite de múltiplos clientes, e a segmentação com a
conferência de integridade e o `ACK`.

## Passo 0 — o formato de cada datagrama (`protocolo.py`)

Cabeçalho de **11 bytes**, tudo em *network byte order* (o `!` do `struct`):

```
magic(2) tipo(1) seq(4) crc32(4)
```

- `magic` = `0x5544` ("UD"): descarta num relance qualquer lixo que caia na porta.
- `seq`: número de sequência do bloco (dá **ordem** e identifica o bloco no ACK).
- `crc32`: cobre cabeçalho + payload; detecta corrupção. **Implementado no próprio programa**
  (tabela do CRC-32 IEEE, polinômio `0xEDB88320`), sem biblioteca externa.

O tamanho do payload não vai no cabeçalho: é o que sobra do datagrama depois dos 11 bytes
(o `recvfrom` já entrega o datagrama inteiro). Cinco tipos de mensagem:

| tipo | direção | conteúdo |
|---|---|---|
| `REQ_GET` | C → S | nome do arquivo |
| `META` | S → C | tamanho, total de blocos, SHA-256 |
| `DATA` | S → C | até 1024 B do arquivo |
| `ACK` | C → S | confirma o bloco `seq` |
| `ERR` | S → C | código + mensagem |

**Por que 1024 B?** Com o cabeçalho de 11 B, o datagrama fica em **1035 B** — abaixo dos
1472 B que cabem numa MTU de 1500 sem o IP fragmentar. Cada perda é de um único datagrama.

## Passo 1 — o cliente pede o arquivo (`cliente.py: baixar`)

Cria um `SocketUDP` com timeout e `SO_RCVBUF` grande, e envia `REQ_GET` com o nome do
arquivo, via `rede.pedir_com_retentativa`, que **reenvia** até vir resposta. Se ninguém
responde, o cliente aborta com mensagem clara — é o caso "cliente antes do servidor".

## Passo 2 — o servidor aceita e abre uma sessão (`servidor.py: servir → atender`)

`servir()` fica em laço na porta 5000 e só aceita `REQ_GET`. Antes de ler o disco, `resolver()`
faz a **sanitização de caminho** (rejeita `..`/separadores e exige que o arquivo esteja dentro
da raiz servida) — responde `ERR ACCESS_DENIED` ou `ERR FILE_NOT_FOUND`. Aprovado, dispara uma
**thread `atender()` com socket próprio em porta efêmera** (modelo TFTP) — é o que permite dois
clientes ao mesmo tempo. A 5000 volta a escutar na hora.

## Passo 3 — o servidor descreve o arquivo (`META`)

`resumo_arquivo()` calcula tamanho, número de blocos e o SHA-256 do arquivo. Vai num `META`,
enviado da porta efêmera da sessão — é por ele que o cliente descobre esse endereço e passa a
falar com ele.

## Passo 4 — transferência e recuperação (Stop-and-Wait)

O servidor envia `DATA seq`, **para, e espera o `ACK seq`** antes do próximo bloco. O cliente
valida o CRC, escreve no offset `seq × 1024`, e responde `ACK seq`.

Se um bloco é perdido (ou descartado de propósito pela simulação), o cliente **não manda o
ACK**. O servidor **estoura o timer** (`timeout esperando ACK do seq N`) e **retransmite** o
bloco, até receber o ACK ou desistir após várias tentativas. Ao final, o cliente recalcula o
**SHA-256** do arquivo montado e compara com o do `META`: se bate, salva e informa sucesso.

---

## Requisitos

Python 3.9 ou superior. Nada além da biblioteca padrão — sem `pip install`.

## Uso

Coloque um arquivo qualquer (imagem, GIF, PDF, vídeo…) na pasta servida:

```
copie o arquivo para  arquivos/    (ex.: arquivos/foto.gif)
```

Servidor (porta obrigatoriamente > 1024), num terminal:

```
python servidor.py --porta 5000 --raiz ./arquivos
```

Cliente, noutro terminal:

```
python cliente.py @127.0.0.1:5000/foto.gif --saida ./downloads --abrir
```

Para **dois clientes simultâneos**, abra um terceiro terminal e rode outro `cliente.py`
pedindo outro arquivo.

### Flags do cliente

| flag | efeito |
|---|---|
| `--descartar 3,7` | descarta de propósito os blocos 3 e 7 (perda determinística, para testar a recuperação) |
| `--timeout 0.3` | segundos sem tráfego antes de considerar o servidor mudo |
| `--abrir` | abre o arquivo baixado ao terminar (útil para imagens e GIFs) |

O cliente imprime cada bloco descartado (`DESCARTANDO seq=...`), e o servidor imprime cada
timeout de ACK e a retransmissão.

### Ver os pacotes no Wireshark

Capture na interface *loopback* com o filtro `udp.port == 5000` (e a porta efêmera da sessão).
Cada datagrama começa por `55 44` (o `magic`), seguido de tipo, `seq` e `crc32` — dá para ler o
cabeçalho byte a byte.

## Verificação manual do hash

Compare o original (em `arquivos/`) com o baixado (em `downloads/`):

```
# Windows
certutil -hashfile arquivos\foto.gif SHA256
certutil -hashfile downloads\foto.gif SHA256
# Linux/MSYS2
sha256sum arquivos/foto.gif downloads/foto.gif
```

Os dois hashes têm que ser iguais.

---

## Referências para estudo

Material conceitual para implementar cada parte. A referência da API de sockets (chamada a
chamada) está em [docs/REDES.md](docs/REDES.md).

**1. Sockets e UDP**
- Python — *Socket Programming HOWTO*: https://docs.python.org/3/howto/sockets.html
- Real Python — *Socket Programming in Python*: https://realpython.com/python-sockets/
- Módulo `socket`: https://docs.python.org/3/library/socket.html
- Beej's Guide to Network Programming: https://beej.us/guide/bgnet/
- Python Wiki — *UDP Communication* (link do enunciado): https://wiki.python.org/moin/UdpCommunication

**2. Confiabilidade — Stop-and-Wait (o coração do trabalho)**
- Kurose & Ross, *Redes de Computadores — uma abordagem top-down*, cap. 3.4 (transferência
  confiável de dados: rdt2.0 → rdt3.0, que é o Stop-and-Wait).
- *Stop-and-Wait ARQ* (link do enunciado): https://en.wikipedia.org/wiki/Stop-and-wait_ARQ

**3. Formato do pacote e integridade**
- `struct`: https://docs.python.org/3/library/struct.html
- `hashlib` (SHA-256): https://docs.python.org/3/library/hashlib.html
- *CRC-32* — o algoritmo, implementado à mão no `protocolo.py`: https://en.wikipedia.org/wiki/Cyclic_redundancy_check
- CRC-32 explicado passo a passo (para entender a tabela): https://www.zlib.net/crc_v3.txt

**4. MTU e fragmentação**
- Cloudflare — *What is MTU?*: https://www.cloudflare.com/learning/network-layer/what-is-mtu/
- *Maximum Transmission Unit*: https://en.wikipedia.org/wiki/Maximum_transmission_unit

**5. Concorrência**
- `threading`: https://docs.python.org/3/library/threading.html

**6. Segurança — Path Traversal**
- OWASP — *Path Traversal* (link do enunciado): https://owasp.org/www-community/attacks/Path_Traversal
- `pathlib` (`resolve`, `is_relative_to`): https://docs.python.org/3/library/pathlib.html

**7. Especificações**
- RFC 768 — *UDP*: https://www.rfc-editor.org/rfc/rfc768
- RFC 1350 — *TFTP* (porta efêmera por sessão): https://www.rfc-editor.org/rfc/rfc1350

## Estado

Implementação completa e enxuta (Stop-and-Wait). Cenários verificados de ponta a ponta
(loopback): transferência limpa; qualquer tipo de arquivo com `--abrir`; recuperação da perda
dos blocos 3 e 7 com timeout+retransmissão no servidor; arquivo inexistente → `FILE_NOT_FOUND`;
path traversal → `ACCESS_DENIED`; dois clientes simultâneos; cliente antes do servidor. Em todos
os casos o SHA-256 do arquivo recebido confere com o do original.
