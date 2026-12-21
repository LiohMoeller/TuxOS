# TuxOS

**Seu computador. Com Linux.**

[Deutsch](README.md) · [English](README.en.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Nederlands](README.nl.md) · Português (Brasil) · [日本語](README.ja.md)

Com o TuxOS, queremos levar a liberdade do Linux ao seu computador. Combinamos o **KDE Plasma** com uma base imutável do Debian Sid para oferecer uma área de trabalho que funciona com Wayland e que você pode personalizar à sua maneira. Pelo Discover, você instala outros aplicativos Flatpak na sua própria conta, enquanto o LUKS2 protege seu diretório pessoal com criptografia.

Talvez você já conheça o Tuxphone, nosso sistema Linux para smartphones. O TuxOS é sua versão para computadores e compartilha tanto os fundamentos técnicos quanto o aplicativo Tuxupdate. Você pode usar o TuxOS de forma independente, sem precisar de smartphone, conta on-line ou serviço em nuvem.

## Baixe o TuxOS

| Plataforma | Estado |
| --- | --- |
| PCs Intel e AMD (64 bits, UEFI) | Release |

**[Baixar ISO · Somas de verificação](https://github.com/LiohMoeller/TuxOS/releases/latest)** · [Todas as versões](https://github.com/LiohMoeller/TuxOS/releases)

> [!WARNING]
> A instalação apaga todo o disco selecionado. Use um disco virtual vazio. Testamos a instalação no QEMU com VirtIO, SATA e NVMe. Ainda faltam testes no VirtualBox e em hardware físico.

## Instale o TuxOS com o instalador gráfico

Quando quiser instalar o TuxOS, abra **Instalar TuxOS** na área de trabalho live. O instalador gráfico vai orientar você em cada etapa.

Estas capturas originais vêm da [build 125](https://github.com/LiohMoeller/TuxOS/actions/runs/50736710278), concluída com sucesso. A tela inicial está em português; as demais mostram o sistema de teste em inglês. Os dados do disco e da conta são exemplos.

### 1. Escolha o idioma

Escolha seu idioma. A tela de boas-vindas apresenta o TuxOS e orienta você nas próximas etapas.

![Escolha o idioma (Build 125)](docs/screenshots/installer-125/installer-pt-BR.png)

### 2. Configure o teclado

Escolha o layout do seu teclado físico e teste letras, números e caracteres especiais no campo de texto.

![Configure o teclado (Build 125)](docs/screenshots/installer-125/keyboard.png)

### 3. Configure região e hora

Escolha sua região e seu fuso horário para que datas, números e horários sejam exibidos corretamente.

![Configure região e hora (Build 125)](docs/screenshots/installer-125/region.png)

### 4. Selecione o disco de destino

Para a versão de teste atual, selecione o SSD virtual vazio. Confira cuidadosamente o nome e o tamanho do disco. **A instalação apaga todos os dados do disco selecionado.**

![Selecione o disco de destino (Build 125)](docs/screenshots/installer-125/drive.png)

### 5. Crie sua conta

Informe seu nome, nome de usuário e um nome para o computador. Escolha uma senha longa e exclusiva para entrar e desbloquear seu diretório pessoal criptografado com LUKS2.

![Crie sua conta (Build 125)](docs/screenshots/installer-125/account.png)

### 6. Revise as configurações

Reserve um momento para revisar o resumo, prestando atenção especial ao disco de destino. Confirme explicitamente que todo o disco pode ser apagado antes de iniciar a instalação.

![Revise as configurações (Build 125)](docs/screenshots/installer-125/review.png)

### 7. Instale o TuxOS

O instalador verifica as assinaturas e configura o sistema. Mantenha o computador ligado e não remova a mídia de instalação ainda.

![Instale o TuxOS (Build 125)](docs/screenshots/installer-125/installation.png)

### 8. Reinicie

Depois que a instalação terminar com sucesso, reinicie o computador e remova a mídia de instalação. Você poderá entrar com sua nova conta.

![Reinicie (Build 125)](docs/screenshots/installer-125/complete.png)

## Primeira inicialização

Após reiniciar, entre com a nova conta no Plasma Login Manager e sua área de trabalho KDE Plasma dará as boas-vindas a você.

![Login do Plasma (build 125)](docs/screenshots/TuxOS-20261221054058-greeter-1.png)

Guarde sua senha em um local seguro, pois sem ela ou um método de recuperação previamente configurado você poderá perder o acesso aos arquivos. Recomendamos manter backups criptografados e separados dos seus arquivos importantes.

## Instale aplicativos

O TuxOS já inclui vários aplicativos, como Firefox, Dolphin, Konsole, Kate, Ark, Spectacle, Gwenview e Okular. Se desejar outros, use o **Discover** para instalar e atualizar Flatpaks do Flathub, configurado para sua conta. Se a lista estiver vazia, verifique a conexão com a Internet e reabra o Discover. Você também pode usar `flatpak remotes --user` para consultar suas fontes pessoais.

![Discover no desktop Plasma instalado (build 27)](docs/screenshots/TuxOS-20261217202918-desktop.webp)

## Como recebo atualizações?

Para manter seu computador atualizado, o **Tuxupdate** cuida do sistema enquanto o Discover gerencia os aplicativos. Ao contrário de uma instalação Debian tradicional, o TuxOS atualiza a base imutável por inteiro, em vez de atualizar pacotes individuais do sistema com apt. Dois slots de sistema permitem voltar à versão anterior disponível quando necessário, sem restaurar arquivos ou configurações pessoais.

![Tuxupdate alpha17 – atualização do sistema (build 125)](docs/screenshots/TuxOS-20261221054058-tuxupdate.png)

O [workflow](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) cria imagens quando há mudanças relevantes, manualmente e toda segunda-feira. O canal público ainda não foi aprovado.

## Ajuda e licenças

Adoraríamos conhecer sua experiência com o TuxOS. Se algo não funcionar como esperado, você pode [relatar um problema](https://github.com/LiohMoeller/TuxOS/issues) informando a versão da imagem e a mensagem de erro. Lembre-se de remover dados pessoais dos logs antes de compartilhá-los.

[Arquitetura](docs/architecture.md) · [Segurança](docs/security.md) · [Testes](docs/validation.md)

Código original sob [GPL-3.0-or-later](LICENSE). Consulte os [créditos](branding/CREDITS) das imagens e dos ícones.

Projetos relacionados: [Tuxphone](https://github.com/LiohMoeller/Tuxphone) · [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate)

## Para desenvolvedores e testadores: experimente o TuxOS no QEMU

[Builds e testes](https://github.com/LiohMoeller/TuxOS/actions) · [Capturas QEMU da build 125](https://github.com/LiohMoeller/TuxOS/actions/runs/50736710278)

[Todas as versões · ISO · Somas de verificação](https://github.com/LiohMoeller/TuxOS/releases)


Nossa VM de referência usa UEFI, dois núcleos de CPU, 6 GiB de RAM e um SSD virtual vazio de 64 GiB. O tamanho mínimo depende da imagem. Siga o [guia de compilação](docs/build.md) para criar uma imagem de teste e verificar as assinaturas e os hashes SHA-256. Um certificado de teste incluído não comprova a autenticidade sozinho.

Inicie a VM com a ISO como unidade óptica e escolha a opção de experimentar ou instalar o TuxOS. As alterações na sessão live desaparecem ao desligar.

