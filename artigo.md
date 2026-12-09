# VII — Testes arquiteturais: como verificar as fronteiras do software

Nos primeiros artigos desta série, dedicamos nossa atenção aos fundamentos da modularidade. Exploramos conceitos como coesão e acoplamento para compreender quais propriedades estruturais precisamos preservar em nossos projetos.

Mas vimos também que a arquitetura não é influenciada apenas por decisões técnicas.

A organização dos times, o orçamento disponível, a cultura e até as relações políticas de uma empresa exercem influência sobre a forma como os sistemas são construídos e evoluem.

No artigo anterior, ao explorarmos a Lei de Conway, vimos como uma organização tradicional, estruturada em silos técnicos, pode encontrar dificuldades ao adotar uma arquitetura orientada a microsserviços.

Imagine uma empresa em que os departamentos de banco de dados, backend e frontend operam de maneira centralizada, atendendo a diversos produtos.

Nesse cenário, algumas situações podem surgir:

- O time de banco de dados pode preferir centralizar os dados dos serviços em um único banco, buscando simplificar a governança e a operação.
- Um time de backend compartilhado entre vários produtos pode se tornar um gargalo para a evolução e publicação de novas funcionalidades.
- A inclusão de um simples campo pode exigir a participação de diferentes gerências, prolongando o processo de decisão e a chegada da funcionalidade à produção.

Nenhuma dessas decisões representa, isoladamente, um erro arquitetural.

Entretanto, quando entram em conflito com as propriedades que pretendíamos preservar — como autonomia dos serviços, independência de implantação e baixo acoplamento —, podem contribuir para um processo gradual de erosão arquitetural.

E aqui encontramos uma dificuldade importante: nem todas essas situações podem ser identificadas por testes convencionais ou ferramentas de análise estática. Algumas dependem de decisões organizacionais; outras podem ser verificadas diretamente na estrutura do código.

**Exatamente por isso, compreender modularidade exige mais do que conhecer estilos arquiteturais. É necessário entender as forças que influenciam a arquitetura e os mecanismos que permitem preservar suas decisões.**

Mas será que existe uma maneira de verificar, ao longo do tempo, se determinadas restrições arquiteturais continuam sendo respeitadas, mesmo diante da rotatividade das equipes e da pressão das entregas?

A resposta é sim.

A partir deste artigo, iniciaremos uma nova etapa da série: exploraremos mecanismos para verificar e preservar determinadas propriedades arquiteturais.

E começaremos por um recurso ainda pouco discutido no desenvolvimento cotidiano: **os testes arquiteturais**.

---

## Ferramentas possíveis para testes arquiteturais

Existem várias opções para verificar regras arquiteturais em um projeto. No ecossistema .NET, podemos considerar:

| Abordagem | Características | Melhor para |
|---|---|---|
| **.NET puro** | Sem dependência adicional; utiliza reflexão e metadados; exige mais código para implementar e manter as verificações | Regras simples e específicas |
| **NetArchTest** | API direta e legível; permite implementar regras estruturais comuns com pouco código | Adoção rápida |
| **ArchUnitNET** | Modelo arquitetural mais rico; permite analisar tipos, membros e dependências; integração com xUnit, NUnit e MSTest | Regras estruturais mais elaboradas |

Para simplificar nosso estudo, vamos utilizar o **ArchUnitNET** em todos os exemplos.

O importante não é a tecnologia escolhida, mas compreender quais problemas estamos tentando resolver e como podemos transformar determinadas decisões arquiteturais em verificações automatizadas.

Os códigos apresentados neste artigo estão disponíveis no repositório:

https://github.com/gilberto-maess/ArchUnitNET/

---

## Contextualizando o projeto

Vamos trabalhar com um sistema simples de chamados que utiliza uma arquitetura monolítica organizada em quatro camadas técnicas, como vemos abaixo:

![Arquitetura em quatro camadas](output/imagegen/arquitetura-camadas.png)

Escolhemos esse estilo por ser bastante comum nas empresas e simples de compreender.

Embora apresente suas próprias forças e fraquezas, nosso objetivo aqui não é avaliar o estilo arquitetural, mas utilizá-lo como base para demonstrar como determinadas regras podem ser verificadas automaticamente.

Para um entendimento mais aprofundado sobre estilos arquiteturais, recomendo a leitura do livro *Fundamentos da Arquitetura de Software*, de Mark Richards e Neal Ford.

### O funcionamento da aplicação

O projeto é uma API simples de gerenciamento de chamados (*tickets*). Ela permite cadastrar um chamado com um título e consultar os chamados já registrados.

Ao criar um chamado pelo endpoint `POST /tickets`, o sistema gera um identificador único, remove os espaços do início e do fim do título e armazena essas informações em memória.

Também chama um serviço que produz uma mensagem de confirmação, sem enviar uma notificação real. A API retorna o identificador e o título do chamado criado.

Para consultar os chamados, o endpoint `GET /tickets` retorna os identificadores e seus respectivos títulos.

O código está organizado em quatro camadas:

- **Apresentação:** recebe as requisições HTTP e devolve as respostas.
- **Aplicação:** coordena a criação do chamado, o armazenamento e a chamada ao serviço de notificações.
- **Domínio:** representa o chamado, com seu identificador e título.
- **Infraestrutura:** mantém os chamados em memória e fornece a normalização dos títulos.

O sistema não utiliza banco de dados: os chamados são perdidos quando a aplicação é encerrada.

Neste exemplo, não há autenticação, edição, exclusão ou acompanhamento de status.

---

## Problemas explorados neste estudo

Toda decisão arquitetural envolve concessões, ou *trade-offs*. Se acreditamos que uma decisão não apresenta nenhuma concessão, talvez ainda não tenhamos identificado suas consequências.

Por isso, os testes arquiteturais precisam estar alinhados às características e restrições que decidimos preservar em nosso projeto.

Não se trata de aplicar indiscriminadamente um conjunto de regras consideradas boas práticas. Trata-se de verificar se a implementação continua respeitando determinadas decisões arquiteturais.

Para este estudo, vamos explorar quatro situações:

| Nível | Teste | O que demonstra |
|---|---|---|
| 1 — Básico | Classes de serviço devem terminar com `Service` | Convenções de código podem ser verificadas automaticamente |
| 2 — Básico | Classes do domínio não podem depender da infraestrutura | Independência do domínio em relação a detalhes técnicos |
| 3 — Intermediário | Controllers não podem acessar repositórios diretamente | Restrição de dependências entre apresentação e acesso a dados |
| 4 — Intermediário | Um módulo de negócio não pode depender diretamente de outro | Proteção das fronteiras modulares |

Começaremos com uma regra simples de nomenclatura, que não representa necessariamente uma restrição arquitetural, mas ajuda a compreender o funcionamento da ferramenta.

Em seguida, avançaremos para regras que protegem diretamente as fronteiras entre camadas e módulos.

O repositório contém duas versões com o mesmo código funcional e as mesmas violações intencionais. Em `sem-testes-arquiteturais`, os quatro testes unitários passam. Em `com-testes-arquiteturais`, esses mesmos testes passam, mas os quatro testes arquiteturais adicionados falham justamente por identificar as violações. Essas falhas são o resultado esperado da demonstração.

---

## Problema 1 — Classes de serviço devem terminar com `Service`

Este é um exemplo simples, mas bastante útil para introduzir o recurso: ele demonstra que regras de organização do código podem ser executadas como testes automatizados.

O ponto importante é que pessoas entram e saem das nossas empresas. Cada desenvolvedor possui suas próprias preferências de codificação, experiências e níveis de conhecimento.

Alguns profissionais podem desconhecer as convenções estabelecidas pelo projeto. Em outros casos, a pressão por uma entrega dentro do prazo pode levar à introdução de código que não respeita esses padrões.

Eventualmente, essas inconsistências acabam registradas como débitos técnicos. Entretanto, sabemos que nem sempre existe disponibilidade para corrigi-las posteriormente, especialmente quando as mesmas pressões continuam presentes.

Veja o exemplo do arquivo:

https://github.com/gilberto-maess/ArchUnitNET/blob/main/com-testes-arquiteturais/Aplicacao/Tickets/Services/TicketHandler.cs

![Classe que viola a convenção de nomenclatura](output/erro-nome-de-servico.png)

A classe `TicketHandler` viola a convenção definida neste projeto: classes de serviço desse módulo devem terminar com `Service`.

Observe que não estamos necessariamente diante de um erro funcional. A aplicação pode continuar funcionando normalmente, e os testes unitários existentes podem passar:

![Testes executados com sucesso](output/testes-com-sucesso.png)

Sem uma regra automatizada específica, essa violação pode passar despercebida pelos testes convencionais e depender exclusivamente da revisão de código.

Ferramentas de análise estática também podem verificar convenções, desde que existam regras apropriadas para isso.

Mas, no cotidiano, com a pressão das entregas, existe a possibilidade de que uma inconsistência como essa não seja percebida durante a revisão.

Então, como podemos assegurar que essa convenção seja respeitada?

Veja o arquivo:

https://github.com/gilberto-maess/ArchUnitNET/blob/main/com-testes-arquiteturais/TestesArquiteturais/ArchitectureTests.cs

![Teste da convenção de nomenclatura](output/teste-assegurar-nome-do-servico.png)

O campo estático `Architecture` disponibiliza o modelo arquitetural construído a partir dos assemblies carregados. A partir desse modelo, podemos declarar nossas regras.

O teste `Nivel1_Servicos_devem_terminar_com_Service` verifica se as classes selecionadas nos namespaces `Tickets.Aplicacao.Tickets.Services` e `Tickets.Aplicacao.Notifications.Services` respeitam a convenção de terminar seus nomes com `Service`.

A escrita é simples e declarativa, permitindo proteger uma convenção definida para o projeto.

E quantas convenções como essa existem em aplicações reais?

Podemos citar algumas: repositórios, comandos, queries, jobs, serviços externos, entre outras.

A falta de padronização também prejudica a compreensão e a navegação do código por desenvolvedores e ferramentas.

E existe uma consequência especialmente interessante no contexto atual: **os agentes de IA também se beneficiam de padrões explícitos e consistentes**.

Quando estabelecemos uma convenção, reduzimos a necessidade de o agente inferir como determinado componente deve ser implementado ou nomeado.

A criação de uma *skill* para orientar um agente, por exemplo, pressupõe que existam padrões ou instruções suficientemente claros.

Portanto, embora esse primeiro exemplo não represente necessariamente uma regra arquitetural, ele demonstra um princípio importante: **aquilo que conseguimos expressar como uma regra verificável pode deixar de depender exclusivamente da disciplina individual dos desenvolvedores.**

---

## Problema 2 — Classes do domínio não podem depender da infraestrutura

Esse exemplo é bastante clássico e tem por objetivo proteger o domínio contra dependências de detalhes técnicos que decidimos manter fora dele.

Uma referência à infraestrutura pode surgir acidentalmente. Em outras situações, pode ser uma decisão consciente do desenvolvedor que está atuando no projeto.

Ao configurar a persistência, podemos introduzir dependências de infraestrutura nas entidades de domínio. Isso depende da abordagem adotada, não de uma exigência da ferramenta. O Entity Framework Core, por exemplo, permite manter os mapeamentos fora das entidades por meio da [Fluent API](https://learn.microsoft.com/en-us/ef/core/modeling/).

A presença dessas dependências não representa necessariamente um erro.

Reforçando o que discutimos anteriormente, **os testes devem ser coerentes com as características arquiteturais que pretendemos preservar**.

Em determinados projetos, os trade-offs podem justificar o uso dessas dependências.

Nesses casos, recomendo fortemente o registro de uma ADR (*Architecture Decision Record*), documentando o contexto, a decisão tomada e suas consequências.

Entretanto, no projeto deste estudo, decidimos que o domínio não deve depender da infraestrutura.

Veja o arquivo:

https://github.com/gilberto-maess/ArchUnitNET/blob/main/com-testes-arquiteturais/Dominio/Ticket.cs

![Domínio dependendo da infraestrutura](output/dominio-depende-de-infra.png)

Como vimos no problema anterior, os testes funcionais podem continuar passando, mesmo quando uma dependência contrária à arquitetura definida é introduzida.

Isso acontece porque os testes funcionais verificam comportamentos específicos, não necessariamente as restrições estruturais do sistema.

Então, como podemos proteger essa fronteira?

O teste `Nivel2_Dominio_nao_pode_depender_de_Infra` expressa essa restrição:

![Teste que protege o domínio](output/teste-dominio-nao-deve-depender-de-infra.png)

Estamos estabelecendo que os tipos selecionados no namespace `Tickets.Dominio` não podem possuir dependências dos tipos identificados no namespace `Tickets.Infra`.

Dessa forma, caso uma alteração introduza uma dependência proibida dentro do escopo analisado, o teste poderá identificar a violação.

Essa regra não se aplica necessariamente a toda arquitetura. Aqui, queremos **identificar alterações que contrariem uma decisão tomada para este projeto durante sua evolução**.

---

## Problema 3 — Controllers não podem acessar repositórios diretamente

Esse é um problema bastante conhecido em aplicações organizadas por camadas técnicas.

Em muitos projetos, encontramos controladores acessando diretamente repositórios ou componentes DAO (*Data Access Object*).

Essa abordagem pode ser válida em determinados contextos. Entretanto, no projeto deste estudo, decidimos que as operações devem passar pela camada de aplicação.

Essa decisão segue a ideia de preservar a passagem por uma camada intermediária: os controllers devem delegar as operações à aplicação, em vez de acessar os repositórios diretamente.

Essa organização busca estabelecer um fluxo de dependências previsível e concentrar a coordenação dos casos de uso na camada de aplicação.

Veja o arquivo:

https://github.com/gilberto-maess/ArchUnitNET/blob/main/com-testes-arquiteturais/Apresentacao/TicketsController.cs

![Controller acessando diretamente o repositório](output/controller-acessando-repo.png)

Observe que o controlador está acessando diretamente o repositório.

Embora a operação possa funcionar corretamente, ela viola a restrição arquitetural que estabelecemos para este projeto.

Para proteger essa característica, podemos implementar o teste `Nivel3_Controllers_nao_podem_acessar_repositorios`, disponível no arquivo:

https://github.com/gilberto-maess/ArchUnitNET/blob/main/com-testes-arquiteturais/TestesArquiteturais/ArchitectureTests.cs

![Teste que impede o acesso direto ao repositório](output/teste-controller-nao-acessa-repo.png)

O teste verifica uma parte dessa decisão: classes com nomes terminados em `Controller` não podem depender de classes com nomes terminados em `Repository`. Isoladamente, ele não garante que todas as operações passem pela aplicação nem verifica todas as dependências entre camadas. Sua cobertura também depende das convenções usadas para identificar esses componentes.

Perceba que a diferença entre o problema 2 e o problema 3 está na fronteira que desejamos proteger.

No problema 2, protegemos o domínio contra dependências da infraestrutura.

No problema 3, restringimos a dependência direta entre apresentação e acesso a dados, como parte da decisão de mediar as operações pela camada de aplicação.

**São regras diferentes, mas ambas expressam decisões sobre como os componentes do sistema podem se relacionar.**

E é justamente essa capacidade de expressar restrições estruturais que torna os testes arquiteturais interessantes.

---

## Problema 4 — Um módulo de negócio não pode depender diretamente de outro

Agora vamos explorar uma situação que se conecta diretamente aos conceitos discutidos nos artigos anteriores desta série.

Neste projeto, Tickets e Notifications são módulos representados por namespaces dentro da camada de aplicação. Eles não são projetos separados e não devem ser confundidos com as quatro camadas técnicas apresentadas anteriormente.

Observe a classe:

https://github.com/gilberto-maess/ArchUnitNET/blob/main/com-testes-arquiteturais/Aplicacao/Tickets/Services/TicketHandler.cs

![Dependência direta entre módulos](output/violacao-problema-4.png)

Perceba que existe uma referência direta à implementação concreta `NotificationService`.

Esse tipo de dependência nos permite recuperar um conceito importante que estudamos anteriormente: **conascência**.

A conascência ocorre quando dois componentes precisam manter algum tipo de concordância para que o sistema continue funcionando corretamente. Dependendo da natureza dessa concordância, uma alteração em um componente pode exigir alterações no outro.

No exemplo apresentado, podemos identificar algumas formas de conascência.

**Conascência de nome**

O consumidor precisa conhecer o nome do método `Notify`.

Se esse método for renomeado para `Send`, o código que o referencia diretamente também precisará ser atualizado, a menos que exista algum mecanismo de compatibilidade.

**Conascência de tipo**

Os componentes precisam concordar sobre os tipos utilizados na comunicação.

Se o contrato do método `Notify` for alterado, por exemplo, modificando o tipo de um parâmetro de `string` para outro tipo incompatível, o consumidor poderá precisar ser adaptado.

**Conascência de significado**

Além dos nomes e tipos, os componentes precisam concordar sobre o significado dos dados compartilhados.

Hoje, a `string` enviada ao método `Notify` representa o título do chamado.

Se o serviço passar a interpretar esse argumento como um identificador de template, mantendo a assinatura do método, o código poderá continuar compilando, mas produzir um comportamento incorreto. O consumidor precisará ser adaptado à nova interpretação.

Esse último exemplo depende da existência de uma interpretação compartilhada do valor, não apenas do uso do tipo `string`.

Nos artigos anteriores, discutimos bastante essas formas de conascência e suas consequências para a modularidade.

E aqui encontramos novamente uma questão fundamental:

**O acoplamento sempre existirá. Nosso objetivo não é eliminá-lo, mas controlar sua natureza e intensidade.**

O teste abaixo, disponível no arquivo `ArchitectureTests.cs`, protege a restrição de dependência que estabelecemos entre os módulos:

https://github.com/gilberto-maess/ArchUnitNET/blob/main/com-testes-arquiteturais/TestesArquiteturais/ArchitectureTests.cs

![Teste de dependência entre módulos](output/teste-modulos-nao-devem-depender-dos-outros.png)

Para resolver o problema apresentado, precisamos remover a dependência direta entre os módulos Tickets e Notifications. Isso inclui a referência à classe concreta `NotificationService`, mas também valeria para uma interface localizada no namespace de Notifications verificado pelo teste.

Uma alternativa que considero bastante interessante é aplicar o **princípio de inversão de dependência**, frequentemente utilizado na arquitetura hexagonal.

Nesse modelo, podemos definir uma porta, representada por uma abstração como `INotificationService`, que estabelece o contrato necessário para realizar a operação. A implementação concreta fica em um adaptador, responsável por atender a esse contrato.

Portas e adaptadores representam papéis arquiteturais e não precisam necessariamente corresponder a projetos ou módulos físicos separados.

Dessa forma, o módulo de tickets passa a depender de uma abstração, enquanto a implementação concreta de notificações depende desse contrato.

Para atender à regra deste exemplo, podemos definir essa abstração em um namespace de contratos, fora dos namespaces de ambos os módulos verificados. A configuração da aplicação conecta o contrato à implementação por injeção de dependência. Se a interface permanecer no namespace de Notifications analisado pelo teste, a dependência proibida continuará existindo.

**A introdução de uma abstração não elimina necessariamente a conascência entre os componentes nem reduz sua força.** Eles continuam precisando concordar sobre o contrato compartilhado.

O benefício está em remover a dependência do consumidor em relação à implementação concreta, permitindo substituir ou evoluir essa implementação sem alterar o consumidor, desde que o contrato seja preservado.

É importante também reconhecer que o teste estrutural não garante, sozinho, que os módulos estejam funcionalmente desacoplados.

Ele verifica determinadas dependências estáticas. Outras formas de acoplamento, como dependências temporais ou comportamentais, exigem mecanismos adicionais de análise.

Mais uma vez, estamos verificando uma decisão arquitetural específica, não tentando demonstrar que toda a arquitetura está correta.

---

## Conclusão

Ao longo deste artigo, vimos que determinadas decisões arquiteturais podem ser transformadas em regras executáveis, verificadas automaticamente durante o desenvolvimento.

Começamos com uma simples convenção de nomenclatura e avançamos até a proteção das fronteiras entre camadas e módulos.

Os exemplos mostraram que os testes unitários podem passar enquanto a implementação viola restrições estruturais. Os testes arquiteturais complementam essas verificações ao tornar os desvios visíveis.

Com isso, estabelecemos mecanismos para preservar determinadas decisões ao longo do desenvolvimento. Quando o contexto mudar, essas decisões e os testes que as representam também precisarão ser revistos.

E talvez esse seja o maior benefício dos testes arquiteturais: reduzir a dependência exclusiva da memória dos desenvolvedores, da documentação e das revisões manuais para preservar algumas características estruturais do software.

Essa proteção se limita às regras declaradas e ao escopo analisado. Testes passando não demonstram, por si só, que a arquitetura é adequada ao problema.

Se conseguimos verificar automaticamente dependências entre módulos, que outras características arquiteturais poderíamos avaliar continuamente?

Desempenho, resiliência, disponibilidade e até aspectos da modularidade podem ser acompanhados por diferentes mecanismos de verificação.

É justamente essa discussão que faremos no próximo artigo, quando exploraremos as **fitness functions arquiteturais**.
