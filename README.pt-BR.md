# TuxOS

**Seu computador. Com Linux.**

[Deutsch](README.md) · [English](README.en.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Nederlands](README.nl.md) · Português (Brasil) · [日本語](README.ja.md)

O TuxOS combina **KDE Plasma** com uma base imutável do Debian Sid. A área de trabalho funciona com Wayland e pode ser personalizada. Instale aplicativos adicionais como Flatpaks na sua conta pelo Discover. Seu diretório pessoal é criptografado com LUKS2.

O TuxOS é a versão desktop do Tuxphone. Os dois projetos compartilham fundamentos técnicos e o Tuxupdate. Não é necessário ter smartphone, conta on-line ou serviço em nuvem.

## Computadores e imagens

| Plataforma | Estado |
| --- | --- |
| PCs Intel e AMD (64 bits, UEFI) | Em desenvolvimento |
| QEMU (AMD64, UEFI) | Testado em VM |

> [!WARNING]
> O TuxOS está no início do desenvolvimento. Ainda não há ISO aprovada. O instalador aceita apenas o disco virtual de teste dedicado. **A instalação apaga todo o disco de destino.** Não use um computador de trabalho por enquanto.

[Builds e testes](https://github.com/LiohMoeller/TuxOS/actions) · [Capturas QEMU da build 32](https://github.com/LiohMoeller/TuxOS/actions/runs/50163060542)

**ISO de teste para QEMU (AMD64):** [Builds de CI atuais](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) · [Build 35 testada](https://github.com/LiohMoeller/TuxOS/actions/runs/50261124669). Escolha uma execução bem-sucedida dos últimos dois dias e baixe `unqualified-ci-media` na seção «Artifacts» (login no GitHub necessário). O arquivo contém a ISO e os arquivos de verificação. Os artefatos expiram após dois dias. Apenas para VMs QEMU de teste isoladas; ISO não aprovada.

## Experimente o TuxOS no QEMU

Nossa VM de referência usa UEFI, dois núcleos de CPU, 6 GiB de RAM e um SSD virtual vazio de 64 GiB. O tamanho mínimo depende da imagem. Siga o [guia de compilação](docs/build.md) para criar uma imagem de teste e verificar as assinaturas e os hashes SHA-256. Um certificado de teste incluído não comprova a autenticidade sozinho.

Inicie a VM com a ISO como unidade óptica e escolha a opção de experimentar ou instalar o TuxOS. As alterações na sessão live desaparecem ao desligar.

## Instale o TuxOS com o instalador gráfico

Abra **Instalar TuxOS** na área de trabalho live.

### 1. Escolha o idioma

A tela de boas-vindas apresenta o TuxOS e orienta você durante a instalação.

![Boas-vindas do instalador TuxOS (build 32)](docs/screenshots/TuxOS-20261217213544-pt-BR.webp)

### 2. Configure teclado e região

Escolha o layout do teclado e teste os caracteres especiais. Depois, selecione a região e o fuso horário.

### 3. Escolha o disco e crie uma conta

Selecione o SSD virtual vazio. Crie sua conta, dê um nome ao computador e escolha uma senha longa e exclusiva. Ela também desbloqueia seu diretório pessoal criptografado.

### 4. Confirme a instalação

Revise o resumo e o disco de destino. A instalação só começa após sua confirmação explícita. Mantenha o computador ligado. Após a conclusão, remova a ISO ao reiniciar.

## Primeira inicialização

Entre com a nova conta no Plasma Login Manager. O KDE Plasma será aberto.

![Login do Plasma (build 32)](docs/screenshots/TuxOS-20261217213544-greeter.webp)

Guarde a senha com segurança. Sem ela ou um método de recuperação previamente configurado, você pode perder o acesso aos arquivos. Mantenha backups criptografados separados.

## Instale aplicativos

O TuxOS inclui Firefox, Dolphin, Konsole, Kate, Ark, Spectacle, Gwenview e Okular. Use o **Discover** para instalar e atualizar Flatpaks do Flathub, configurado para sua conta. Se a lista estiver vazia, verifique a conexão e reabra o Discover. `flatpak remotes --user` mostra suas fontes pessoais.

![Discover no desktop Plasma instalado (build 27)](docs/screenshots/TuxOS-20261217202918-desktop.webp)

## Como recebo atualizações?

Use o **Tuxupdate** para atualizações do sistema e o Discover para os aplicativos. A base imutável é atualizada por inteiro, não por pacotes individuais com apt. Dois slots de sistema permitem voltar à versão anterior disponível, sem restaurar arquivos e configurações pessoais.

![Tuxupdate alpha8 – atualização do sistema (build 32)](docs/screenshots/TuxOS-20261217213544-tuxupdate.webp)

O [workflow](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) cria imagens quando há mudanças relevantes, manualmente e toda segunda-feira. O canal público ainda não foi aprovado.

## Ajuda e licenças

[Relate um problema](https://github.com/LiohMoeller/TuxOS/issues) com a versão da imagem e o erro. Remova dados pessoais dos logs.

[Arquitetura](docs/architecture.md) · [Segurança](docs/security.md) · [Testes](docs/validation.md)

Código original sob [GPL-3.0-or-later](LICENSE). Consulte os [créditos](branding/CREDITS) das imagens e dos ícones.

Projetos relacionados: [Tuxphone](https://github.com/LiohMoeller/Tuxphone) · [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate)
