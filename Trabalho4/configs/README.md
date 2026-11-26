# Configs prontas para colar — Trabalho 4

Os `.pkt` do Packet Tracer são binários (só o programa gera), então a **topologia**
(arrastar equipamentos + ligar cabos + IP dos PCs) é feita na mão. O que estava lento
— digitar comando por comando — está resolvido aqui: cada `.txt` é um **bloco pronto
para colar**.

## Como colar (vale para todo arquivo desta pasta)

1. Abra o `.txt`, **Ctrl+A** (selecionar tudo) → **Ctrl+C**.
2. No Packet Tracer, clique no equipamento → aba **CLI** → clique na área preta → **Ctrl+V**.
3. O bloco inteiro executa. As linhas que começam com `!` são **comentários** (o IOS ignora).
4. No **roteador**, se aparecer *"Continue with configuration dialog? [yes/no]"*, digite
   **no** e Enter **antes** de colar.
5. Se o Packet Tracer "comer" alguma linha (raro, cola rápido demais), só redigite aquela linha.

> Dica: cada bloco começa em `enable` e termina mostrando a verificação (`show ...`) —
> já tire o print dessa tela.

---

## Cenário 1 — 1 switch, 4 PCs → `cenario1_switch.txt`

Equipamentos: 1 switch **2960** + 4 **PC**. Cabos: **Copper Straight-Through**.

| PC  | porta switch | VLAN | IP (máscara 255.255.255.0, sem gateway) |
|-----|--------------|------|------------------------------------------|
| PC1 | Fa0/1        | 10   | 192.168.10.11 |
| PC2 | Fa0/2        | 10   | 192.168.10.12 |
| PC3 | Fa0/3        | 20   | 192.168.20.11 |
| PC4 | Fa0/4        | 20   | 192.168.20.12 |

Cole `cenario1_switch.txt` no switch. Testes: PC1 → `ping 192.168.10.12` (Reply) /
PC1 → `ping 192.168.20.11` (timeout).

---

## Cenário 2A — 2 switches + trunk → `cenario2_SW1.txt` e `cenario2_SW2.txt`

Equipamentos: 2 switches **2960** (SW1, SW2) + 4 PC.
Cabos: PCs com **Straight-Through**; **SW1 Gig0/1 ↔ SW2 Gig0/1** com **Copper Cross-Over** (= trunk).

| PC  | switch/porta | VLAN | IP            |
|-----|--------------|------|---------------|
| PC1 | SW1 / Fa0/1  | 10   | 192.168.10.11 |
| PC2 | SW1 / Fa0/3  | 20   | 192.168.20.11 |
| PC3 | SW2 / Fa0/1  | 10   | 192.168.10.12 |
| PC4 | SW2 / Fa0/3  | 20   | 192.168.20.12 |

Cole `cenario2_SW1.txt` no SW1 e `cenario2_SW2.txt` no SW2. Faça os **4 pings** (2 Reply + 2 timeout):

1. PC1 → `ping 192.168.10.12` (PC3, V10) → **Reply** (trunk leva a VLAN 10)
2. PC2 → `ping 192.168.20.12` (PC4, V20) → **Reply** (trunk leva a VLAN 20)
3. PC1 → `ping 192.168.20.11` (PC2, V20) → **timeout** (VLANs diferentes, mesmo switch)
4. PC1 → `ping 192.168.20.12` (PC4, V20) → **timeout** (VLANs diferentes, via trunk)

---

## Cenário 2B — roteamento inter-VLAN → `cenario2B_SW1.txt` e `cenario2B_router.txt`

Mantenha o 2A e **adicione um Router 1941**. Cabo **Straight-Through**: **Router Gig0/0 ↔ SW1 Gig0/2**.
Nos PCs, preencha o **Default Gateway**: VLAN 10 → `192.168.10.1`, VLAN 20 → `192.168.20.1`.

1. Cole `cenario2B_SW1.txt` no **SW1** (transforma a Gig0/2 em trunk pro roteador).
2. Cole `cenario2B_router.txt` no **Router**.

Faça os **4 pings** (agora todos Reply):

1. PC1 → `ping 192.168.10.1` (gateway) → **Reply** (alcança o roteador)
2. PC1 → `ping 192.168.20.11` (PC2, V20, mesmo switch) → **Reply** (roteado; era timeout no A)
3. PC1 → `ping 192.168.20.12` (PC4, V20, outro switch) → **Reply** (trunk + roteador; era timeout no A)
4. PC1 → `ping 192.168.10.12` (PC3, V10, outro switch) → **Reply** (intra-VLAN continua ok)

---

## Cenário 3 (opcional, +1,0) — STP → `cenario3_SW1.txt` e `cenario3_SW2.txt`

**Salve o `.pkt` antes.** Adicione um **2º cabo Cross-Over**: **SW1 Gig0/2 ↔ SW2 Gig0/2**
(cria o laço). Se estiver vindo do 2B, use outro par de portas livres para o laço.

- Cole `cenario3_SW1.txt` (mostra o STP: uma porta em `BLK` e o Root Bridge).
- Para demonstrar a tempestade sem STP, cole a 2ª metade do arquivo nos **dois** switches, gere
  broadcast e observe; depois reabilite o STP (3ª metade). Siga os comentários dentro do arquivo.
