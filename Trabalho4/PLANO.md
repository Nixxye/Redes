# Trabalho 4 — VLANs no Cisco Packet Tracer (guia passo a passo, do zero)

ICSR30 — UTFPR/DAINF — Prof. Mauro Fonseca.

**Este trabalho não é programação e NÃO tem vídeo.** É um laboratório no **Packet Tracer**, e a
entrega é **um PDF** com os comandos (em ordem e comentados) e os prints da configuração e dos
pings. Este guia assume que você **nunca usou o software** — ele diz onde clicar.

## Pontuação (10,00 + 1,00 extra)

| Item | Pontos |
|---|---|
| Cenário 1 — VLANs num único switch | 2,00 |
| Cenário 2 — Trunk 802.1Q entre switches | 2,00 |
| Cenário 2 — Roteamento Inter-VLAN | 2,00 |
| Comandos documentados (em ordem e comentados) | 2,00 |
| Prints da configuração e dos pings | 2,00 |
| Cenário 3 (opcional) — STP | +1,00 |

> Os 4,0 de "comandos" + "prints" saem de **documentar enquanto faz**. Vá colando os comandos
> num documento e tirando um print a cada teste — não deixe para o fim.

## Redes usadas (decoreba rápida)

- **VLAN 10 = Professores** → rede `192.168.10.0/24`, gateway `192.168.10.1`
- **VLAN 20 = Alunos** → rede `192.168.20.0/24`, gateway `192.168.20.1`

---

# Passo 0 — Primeiro contato: onde fica cada coisa

Abra o **Cisco Packet Tracer**. A tela tem: um **menu** no topo, uma **área branca grande** no
meio (onde você monta a rede) e, no **canto inferior esquerdo**, a **caixa de equipamentos**.

> Se pedir login (Cisco NetAcad), dá para clicar em **"Guest Login"** e esperar uns segundos.

## 0-A) Como colocar um equipamento na tela

1. No **canto inferior esquerdo** há duas filas de ícones. A fila de baixo são as **categorias**.
2. Para um **switch**: clique na categoria **Network Devices** (ícone de switch/roteador) → na
   fila de cima aparece **Switches** → clique nele → à direita aparecem os modelos → ache o
   **"2960"**.
3. **Clique no modelo** e depois **clique na área branca** para soltar o equipamento ali. (Ou
   arraste o modelo para a área branca.)
4. Para um **roteador**: Network Devices → **Routers** → **"1941"**.
5. Para os **PCs**: categoria **End Devices** → modelo **"PC"** → clique na área branca (repita
   para colocar quantos PCs precisar).

> Passando o mouse sobre um equipamento, o nome dele aparece embaixo — útil para conferir.

## 0-B) Como ligar um cabo entre dois equipamentos

1. Na caixa de equipamentos, clique na categoria **Connections** (ícone de um **raio laranja**).
2. Aparecem os tipos de cabo. Use:
   - **Copper Straight-Through** (linha cheia) → PC↔switch e switch↔roteador.
   - **Copper Cross-Over** (linha tracejada) → switch↔switch.
3. Clique no **tipo de cabo**, depois **clique no primeiro equipamento** → abre um menu de portas
   → **escolha a porta** (ex.: `FastEthernet0/1`). Depois **clique no segundo equipamento** →
   escolha a porta dele.
4. O cabo aparece. As bolinhas nas pontas ficam **verdes** quando a porta está ativa (pode levar
   alguns segundos; no switch às vezes fica laranja um instante por causa do STP).

> Se errar a porta, clique na ferramenta **Delete** (ícone X, na barra de ferramentas à direita)
> e clique no cabo para apagá-lo.

## 0-C) Como configurar o IP de um PC

1. **Clique no PC** → abre a janela dele.
2. Vá na aba **Desktop** → clique em **IP Configuration**.
3. Marque **Static** e preencha **IPv4 Address**, **Subnet Mask** (`255.255.255.0`) e, quando o
   cenário tiver roteador, o **Default Gateway**.
4. Feche a janela (X no canto).

## 0-D) Como digitar comandos num switch/roteador (a parte que vale nota)

1. **Clique no switch (ou roteador)** → abra a aba **CLI**.
2. Clique na área preta e digite os comandos (abaixo, em cada cenário).
3. Num **roteador**, se aparecer *"Continue with configuration dialog? [yes/no]"*, digite **no**
   e Enter.
4. Dica: `enable` entra no modo privilegiado (`>` vira `#`); `configure terminal` entra no modo
   de configuração; `end` volta; `exit` sobe um nível.

## 0-E) Como testar com ping

1. **Clique no PC** → aba **Desktop** → **Command Prompt**.
2. Digite, por ex., `ping 192.168.10.12` e Enter.
3. **Reply** = comunicou. **Request timed out / Destination host unreachable** = não comunicou.

## 0-F) Salvar e tirar print

- Salvar: **File → Save As** (crie um `.pkt`). Salve sempre, e **antes do Cenário 3**.
- Print: use o **Print Screen** do Windows ou a **Ferramenta de Captura** (Win+Shift+S) para
  recortar a tela com a configuração/ping e colar no seu documento.

---

# Passo 1 — Cenário 1: VLANs num único switch (2,00)

**Monte:** 1 switch **2960** + 4 **PCs**. Ligue com **Copper Straight-Through** (0-B):

| PC | porta do switch | VLAN | IP (0-C) |
|---|---|---|---|
| PC1 | Fa0/1 | 10 | 192.168.10.11 /24 |
| PC2 | Fa0/2 | 10 | 192.168.10.12 /24 |
| PC3 | Fa0/3 | 20 | 192.168.20.11 /24 |
| PC4 | Fa0/4 | 20 | 192.168.20.12 /24 |

**Abra a CLI do switch (0-D)** e digite:

```
enable
configure terminal
vlan 10
 name Professores
vlan 20
 name Alunos
exit
interface range fastEthernet 0/1 - 2
 switchport mode access
 switchport access vlan 10
exit
interface range fastEthernet 0/3 - 4
 switchport mode access
 switchport access vlan 20
exit
end
show vlan brief
```

**Teste (0-E):**

| de | ping para | esperado | por quê |
|---|---|---|---|
| PC1 | 192.168.10.12 (PC2) | **Reply** | mesma VLAN (VLAN 10) |
| PC1 | 192.168.20.11 (PC3) | **timeout** | VLANs diferentes, isoladas |

**Prints:** a tela do `show vlan brief` + o ping que **funciona** + o que **falha**.

---

# Passo 2 — Cenário 2 Parte A: Trunk 802.1Q entre dois switches (2,00)

**Monte:** 2 switches **2960** (SW1 e SW2) + 4 PCs. Ligue SW1↔SW2 com **Copper Cross-Over** entre
`SW1 Gig0/1` e `SW2 Gig0/1` (esse é o **trunk**). Os PCs com **Straight-Through**:

| PC | switch / porta | VLAN | IP |
|---|---|---|---|
| PC1 | SW1 / Fa0/1 | 10 | 192.168.10.11 /24 |
| PC2 | SW1 / Fa0/3 | 20 | 192.168.20.11 /24 |
| PC3 | SW2 / Fa0/1 | 10 | 192.168.10.12 /24 |
| PC4 | SW2 / Fa0/3 | 20 | 192.168.20.12 /24 |

**Na CLI de CADA switch (SW1 e SW2)** digite o mesmo bloco:

```
enable
configure terminal
vlan 10
 name Professores
vlan 20
 name Alunos
exit
interface fastEthernet 0/1
 switchport mode access
 switchport access vlan 10
exit
interface fastEthernet 0/3
 switchport mode access
 switchport access vlan 20
exit
interface gigabitEthernet 0/1
 switchport mode trunk
 switchport trunk allowed vlan 10,20
exit
end
show interfaces trunk
```

**Teste:**

| # | de | ping para | esperado | prova |
|---|---|---|---|---|
| 1 | PC1 (SW1, V10) | 192.168.10.12 (PC3, SW2, V10) | **Reply** | VLAN 10 atravessa o trunk entre os switches |
| 2 | PC2 (SW1, V20) | 192.168.20.12 (PC4, SW2, V20) | **Reply** | VLAN 20 **também** atravessa o trunk |
| 3 | PC1 (SW1, V10) | 192.168.20.11 (PC2, SW1, V20) | **timeout** | VLANs diferentes no mesmo switch (isoladas) |
| 4 | PC1 (SW1, V10) | 192.168.20.12 (PC4, SW2, V20) | **timeout** | VLANs diferentes; o trunk transporta mas não roteia |

> Os pings 1 e 2 (os dois com Reply) provam que o trunk carrega **as duas** VLANs; os pings 3 e 4
> (timeout) provam o isolamento dentro do switch e através do trunk.

**Prints:** `show interfaces trunk` (mostra VLANs 10,20) + os **4 pings** (os 2 que funcionam e os
2 que falham).

---

# Passo 3 — Cenário 2 Parte B: Roteamento Inter-VLAN (router-on-a-stick) (2,00)

**Monte:** mantenha o cenário 2A e **adicione um Router 1941**. Ligue `Router Gig0/0` ao
`SW1 Gig0/2` com **Copper Straight-Through**.

**Preencha o Default Gateway nos PCs (0-C):** agora que os PCs vão falar entre VLANs, cada um
precisa saber por onde "sair" da sua rede — esse é o **Default Gateway**, que é o IP do roteador
**na rede daquele PC**. A regra é simples: o gateway é o `.1` da própria rede do PC.

| PC (pela porta do switch) | VLAN | IP | Default Gateway |
|---|---|---|---|
| ...Fa0/1 de cada switch | 10 | 192.168.10.x | **192.168.10.1** |
| ...Fa0/3 de cada switch | 20 | 192.168.20.x | **192.168.20.1** |

> **Atenção:** no campo Default Gateway, `0.0.0.0` significa **vazio** (não configurado). Clique no
> campo, apague o `0.0.0.0` e digite o `.1`. Gateway em branco ou errado = ping entre VLANs dá
> **timeout** mesmo com o roteador certo (é o erro mais comum deste passo).

**Se o cabo do roteador ficar com as setas vermelhas 🔴** (porta down), é porque a config abaixo
ainda não foi aplicada: confira que você colou o trunk da `Gig0/2` **no SW1** e o bloco com
`no shutdown` + subinterfaces **no Router**. Depois de ambos, as setas ficam **verdes**.

**Na CLI do SW1**, torne a porta do roteador um trunk:

```
configure terminal
interface gigabitEthernet 0/2
 switchport mode trunk
 switchport trunk allowed vlan 10,20
exit
end
```

**Na CLI do Router** (uma "subinterface" por VLAN — é o router-on-a-stick):

```
enable
configure terminal
interface gigabitEthernet 0/0
 no shutdown
exit
interface gigabitEthernet 0/0.10
 encapsulation dot1Q 10
 ip address 192.168.10.1 255.255.255.0
exit
interface gigabitEthernet 0/0.20
 encapsulation dot1Q 20
 ip address 192.168.20.1 255.255.255.0
exit
end
show ip interface brief
```

**Teste (agora comunica entre VLANs) — todos devem dar Reply:**

| # | de | ping para | o que prova |
|---|---|---|---|
| 1 | PC1 (V10) | 192.168.10.1 (gateway) | o PC alcança o roteador (se falhar: gateway/cabo, não roteamento) |
| 2 | PC1 (V10) | 192.168.20.11 (PC2, V20, mesmo switch) | inter-VLAN **roteado** — era timeout na Parte A |
| 3 | PC1 (V10) | 192.168.20.12 (PC4, V20, outro switch) | inter-VLAN via trunk + roteador — era timeout na Parte A |
| 4 | PC1 (V10) | 192.168.10.12 (PC3, V10, outro switch) | intra-VLAN continua funcionando |

> Os pings 2 e 3 são a prova principal do roteamento (os mesmos que **falhavam** na Parte A agora
> dão Reply). O 1 é diagnóstico e o 4 confirma que o tráfego da mesma VLAN não quebrou.

**Prints:** `show ip interface brief` (as subinterfaces `.10` e `.20` *up*) + os **4 pings**
(com destaque para os 2 inter-VLAN que agora funcionam).

---

# Passo 4 — Cenário 3 (OPCIONAL, +1,00): STP e tempestade de broadcast

> **Salve o `.pkt` antes!** Sem STP, a tempestade trava o Packet Tracer. Use topologia pequena.

**Monte o laço:** ligue SW1 e SW2 por um **segundo cabo** (**Cross-Over**), ex.:
`SW1 Gig0/2 ↔ SW2 Gig0/2` (além do Gig0/1 que já existe). Agora há dois caminhos = laço.

**Deixe 2 PCs na mesma VLAN** para poder pingar entre eles (um em cada switch), ex.:
`PCa` em SW1 (VLAN 10, `192.168.10.11`) e `PCb` em SW2 (VLAN 10, `192.168.10.12`).

**Com STP (ligado por padrão) — na CLI de um switch:**

```
show spanning-tree vlan 10
```
- Veja que **uma porta fica em `BLK` (Blocking)** e identifique o **Root Bridge** (menor Bridge
  ID).

**Teste (STP ligado):**

| de | ping para | esperado | por quê |
|---|---|---|---|
| PCa | 192.168.10.12 (PCb) | **Reply** | o STP bloqueou a porta redundante e cortou o laço — a rede funciona normal, mesmo com o cabo extra |

**Sem STP (demonstrar a tempestade) — nos DOIS switches:**

```
configure terminal
no spanning-tree vlan 10
no spanning-tree vlan 20
end
clear mac address-table dynamic
```
**Teste (STP desligado — a tempestade):**

| de | ping para | esperado | por quê |
|---|---|---|---|
| PCa | 192.168.10.99 (IP inexistente) | pedido de ARP **sem resposta** que vira broadcast e **circula no laço pra sempre** | não há TTL na camada 2; o quadro se multiplica e inunda a rede |
| PCa | 192.168.10.12 (PCb) | **timeout / perda alta / latências enormes** | a tempestade congestiona os links e os switches travam |

- Rode também `show mac address-table` algumas vezes: a tabela fica **instável** (o MAC do PCa
  "pula" entre as portas, porque o mesmo quadro chega pelos dois caminhos do laço).

**Reabilite o STP ao final:**

```
configure terminal
spanning-tree vlan 10
spanning-tree vlan 20
end
```

**Teste (STP de volta):**

| de | ping para | esperado | por quê |
|---|---|---|---|
| PCa | 192.168.10.12 (PCb) | **Reply** (depois de alguns segundos) | o STP reconverge, bloqueia a porta redundante de novo e a rede volta ao normal |

> O STP leva ~30 s para reconverger; espere as bolinhas do cabo voltarem a verde antes de pingar.

**Prints:** `show spanning-tree vlan 10` com a porta em **Blocking** e o Root Bridge + o ping
**funcionando com STP** + a evidência da **tempestade com STP desligado** (ping com perda e/ou a
tabela MAC instável).

---

# Passo 5 — Montar o PDF de entrega (2,00 comandos + 2,00 prints)

O PDF deve ter, **em ordem**:

1. **Todos os comandos**, por cenário, **comentados** (uma frase dizendo o que cada bloco faz) —
   os blocos acima já estão na ordem certa.
2. **Prints** de cada cenário: a verificação (`show vlan brief`, `show interfaces trunk`,
   `show ip interface brief`, `show spanning-tree`) **e** o resultado dos **pings**.
3. As **justificativas** abaixo.
4. (Opcional) anexar o arquivo **`.pkt`**.

## Justificativas (responda no PDF — o enunciado cobra "saber justificar")

- **Por que não usar a VLAN 1 para tráfego de usuário?** É a VLAN padrão da Cisco (não pode ser
  criada/renomeada/excluída e todas as portas nascem nela); por segurança usa-se VLANs explícitas.
- **O que define o domínio de broadcast de cada host?** A **VLAN da porta de acesso** — cada VLAN
  é um domínio de broadcast separado.
- **Como o trunk leva várias VLANs e por que não as interliga?** Ele marca cada quadro com a **tag
  802.1Q** (o número da VLAN) e transporta tudo num cabo só; mas só transporta — não roteia.
- **Por que inter-VLAN exige camada 3?** Cada VLAN é uma rede IP distinta; passar de uma para
  outra é **roteamento** (por IP), feito pelo roteador com subinterfaces `encapsulation dot1Q`.
- **(Cenário 3) Por que o laço sem STP vira tempestade e como o STP evita?** Broadcast em laço de
  camada 2 **circula para sempre** (não há TTL) e inunda a rede; o **STP** elege um **Root Bridge**
  e põe a porta redundante em **Blocking**, cortando o laço sem perder a redundância.

---

# Checklist final

- [ ] Cenário 1 pronto + prints (vlan brief, ping ok, ping falha).
- [ ] Cenário 2A: trunk entre switches + `show interfaces trunk` + pings.
- [ ] Cenário 2B: roteador com subinterfaces + ping entre VLANs funcionando.
- [ ] Comandos no PDF, em ordem e comentados.
- [ ] Prints de config e de pings de cada cenário.
- [ ] (Opcional) Cenário 3 + o `.pkt`.
- [ ] Entregar o **PDF** no Classroom (sem vídeo).
