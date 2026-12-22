# TuxOS

**Seu computador. Com Linux.**

[Deutsch](README.md) · [English](README.en.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Nederlands](README.nl.md) · Português (Brasil) · [日本語](README.ja.md)

Com o TuxOS, queremos levar a liberdade do Linux ao seu computador. Combinamos o **KDE Plasma** com uma base imutável do Debian Sid para oferecer uma área de trabalho que funciona com Wayland e que você pode personalizar à sua maneira. Pelo Discover, você instala outros aplicativos Flatpak na sua própria conta, enquanto o LUKS2 protege seu diretório pessoal com criptografia.

Talvez você já conheça o [Tuxphone](https://tuxphone.spacefun.ch/), nosso sistema Linux para smartphones. O TuxOS é sua versão para computadores e compartilha tanto os fundamentos técnicos quanto o aplicativo Tuxupdate. Você pode usar o TuxOS de forma independente, sem precisar de smartphone, conta on-line ou serviço em nuvem.

## Baixe o TuxOS

| Plataforma | Estado |
| --- | --- |
| PCs Intel e AMD (64 bits, UEFI) | Release |

Se você usa uma versão com UKI, faça um backup antes de reinstalar o TuxOS. Se o firmware confiar no shim do Debian, você poderá usar o Secure Boot sem registrar uma chave do TuxOS. A assinatura do kernel não cobre o initramfs separado nem os parâmetros de inicialização.

**UEFI necessário:** o TuxOS inicializa apenas no modo UEFI. A inicialização pelo BIOS tradicional (Legacy Boot) não é compatível. Ative o UEFI também nas máquinas virtuais, por exemplo, por meio do OVMF no QEMU/KVM.

**[Baixar ISO · Somas de verificação](https://github.com/LiohMoeller/TuxOS/releases/latest)** · [Todas as versões](https://github.com/LiohMoeller/TuxOS/releases)

> [!WARNING]
> A instalação apaga todo o disco selecionado. Use um disco virtual vazio. Testamos a instalação no QEMU com VirtIO, SATA e NVMe.

## Instale o TuxOS com o instalador gráfico

Quando quiser instalar o TuxOS, abra **Instalar TuxOS** na área de trabalho live. O instalador gráfico vai orientar você em cada etapa.

### 1. Escolha o idioma

Escolha seu idioma. A tela de boas-vindas apresenta o TuxOS e orienta você nas próximas etapas.

![Escolha o idioma](docs/screenshots/installer-current/installer-pt-BR.png)

### 2. Configure o teclado

Escolha o layout do seu teclado físico e teste letras, números e caracteres especiais no campo de texto.

![Configure o teclado](docs/screenshots/installer-current/keyboard.png)

### 3. Configure região e hora

Escolha sua região e seu fuso horário para que datas, números e horários sejam exibidos corretamente.

![Configure região e hora](docs/screenshots/installer-current/region.png)

### 4. Selecione o disco de destino

Selecione o disco em que deseja instalar o TuxOS. Confira o nome e a capacidade para ter certeza de que selecionou o disco correto. **A instalação apaga todos os dados do disco selecionado.**

![Selecione o disco de destino](docs/screenshots/installer-current/drive.png)

### 5. Crie sua conta

Informe seu nome, nome de usuário e um nome para o computador. Escolha uma senha longa e exclusiva para entrar e desbloquear seu diretório pessoal criptografado com LUKS2.

![Crie sua conta](docs/screenshots/installer-current/account.png)

### 6. Revise as configurações

Reserve um momento para revisar o resumo, prestando atenção especial ao disco de destino. Confirme explicitamente que todo o disco pode ser apagado antes de iniciar a instalação.

![Revise as configurações](docs/screenshots/installer-current/review.png)

### 7. Instale o TuxOS

O instalador verifica as assinaturas e configura o sistema. Mantenha o computador ligado e não remova a mídia de instalação ainda.

![Instale o TuxOS](docs/screenshots/installer-current/installation.png)

### 8. Reinicie

Depois que a instalação terminar com sucesso, reinicie o computador e remova a mídia de instalação. Você poderá entrar com sua nova conta.

![Reinicie](docs/screenshots/installer-current/complete.png)

## Primeira inicialização

Após reiniciar, entre com a nova conta no Plasma Login Manager e sua área de trabalho KDE Plasma dará as boas-vindas a você.

![Login do Plasma](docs/screenshots/desktop-current/greeter-1.png)

Guarde sua senha em um local seguro, pois sem ela você poderá perder o acesso aos arquivos. Recomendamos manter backups criptografados e separados dos seus arquivos importantes.

## Instale aplicativos

O TuxOS já inclui vários aplicativos, como Firefox, Dolphin, Konsole, Kate, Ark, Spectacle, Gwenview e Okular. Se desejar outros, use o **Discover** para instalar e atualizar Flatpaks do Flathub, configurado para sua conta. Se a lista estiver vazia, verifique a conexão com a Internet e reabra o Discover. Você também pode usar `flatpak remotes --user` para consultar suas fontes pessoais.

![Discover no desktop Plasma instalado](docs/screenshots/desktop-current/plasma-discover.png)

## Como recebo atualizações?

Para manter seu computador atualizado, o **Tuxupdate** cuida do sistema enquanto o Discover gerencia os aplicativos. Ao contrário de uma instalação Debian tradicional, o TuxOS atualiza a base imutável por inteiro, em vez de atualizar pacotes individuais do sistema com apt. Dois slots de sistema permitem voltar à versão anterior disponível quando necessário, sem restaurar arquivos ou configurações pessoais.

![Tuxupdate – atualização do sistema](docs/screenshots/desktop-current/tuxupdate.png)

O [workflow](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) cria imagens quando há mudanças relevantes, manualmente e toda segunda-feira.

## Ajuda e licenças

Adoraríamos conhecer sua experiência com o TuxOS. Se algo não funcionar como esperado, você pode [relatar um problema](https://github.com/LiohMoeller/TuxOS/issues) informando a versão da imagem e a mensagem de erro. Lembre-se de remover dados pessoais dos logs antes de compartilhá-los.

[Arquitetura](docs/architecture.md) · [Segurança](docs/security.md) · [Testes](docs/validation.md)

Código original sob [GPL-3.0-or-later](LICENSE). Consulte os [créditos](branding/CREDITS) das imagens e dos ícones.

Projetos relacionados: [Tuxphone](https://tuxphone.spacefun.ch/) · [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate)

## Para desenvolvedores e testadores: experimente o TuxOS no QEMU

[Builds e testes](https://github.com/LiohMoeller/TuxOS/actions)

[Todas as versões · ISO · Somas de verificação](https://github.com/LiohMoeller/TuxOS/releases)

Nossa VM de referência usa UEFI, dois núcleos de CPU, 6 GiB de RAM e um SSD virtual vazio de 64 GiB. O tamanho mínimo depende da imagem. Siga o [guia de compilação](docs/build.md) para criar uma imagem de teste e verificar as assinaturas e os hashes SHA-256. Um certificado de teste incluído não comprova a autenticidade sozinho.

Inicie a VM com a ISO como unidade óptica e escolha **TuxOS Live**. As alterações na sessão live desaparecem ao desligar.
