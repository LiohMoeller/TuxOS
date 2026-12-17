# TuxOS

**Seu computador. Com Linux.**

O TuxOS reúne Debian Sid, Plasma 6 e Wayland em PCs AMD64. Compartilha o Tuxupdate com o Tuxphone. A instalação dispensa celular, conta on-line e serviços em nuvem.

![Instalador do TuxOS no desktop live](docs/screenshots/TuxOS-20261217202918-pt-BR.webp)

![Novo gerenciador de login do Plasma](docs/screenshots/TuxOS-20261217202918-greeter.webp)

[Desktop Plasma instalado com Discover](docs/screenshots/TuxOS-20261217202918-desktop.webp) · [Tuxupdate](docs/screenshots/TuxOS-20261217202918-tuxupdate.webp) · [Capturas originais do QEMU da compilação 27 (20261217202918)](https://github.com/LiohMoeller/TuxOS/actions/runs/50150181095)

> Em desenvolvimento. Ainda não há ISO aprovada. Os [resultados de testes](https://github.com/LiohMoeller/TuxOS/actions) são temporários. O instalador aceita apenas o disco de teste dedicado do QEMU.

## Instalação

A máquina virtual de referência usa UEFI, dois núcleos, 6 GiB de memória e um disco vazio de 64 GiB. O mínimo depende do tamanho da imagem. Siga o [guia de compilação](docs/build.md) para conferir a impressão digital do certificado com uma fonte independente, verificar a assinatura de SHA256SUMS e validar os arquivos. O certificado de teste fornecido sozinho não garante a origem.

Inicie a ISO como disco óptico virtual. Para uma futura ISO híbrida aprovada, grave a imagem completa em um pendrive vazio com o KDE ISO Image Writer. Confira o modelo e a capacidade. Todo o conteúdo será apagado.

A sessão live descarta as alterações ao desligar. Abra **Instalar TuxOS**, escolha o idioma, teste o teclado e confira a região e o fuso horário. Selecione um disco vazio, crie a conta e revise as partições. A confirmação autoriza apagar o disco inteiro. Ainda não há suporte a inicialização dupla. Remova a mídia ao reiniciar após uma instalação bem-sucedida.

## Aplicativos e criptografia

Dolphin, Konsole, Kate, Discover e Firefox do Sid estão incluídos. O Flathub é configurado por usuário com dados locais. O download de aplicativos exige internet. Confira a fonte com `flatpak remotes --user`. A remoção voluntária é respeitada após a configuração inicial.

O primeiro usuário recebe sudo. O systemd-homed gerencia uma pasta pessoal LUKS2 por usuário. Use `homectl passwd` para trocar a senha e `sudo homectl create NOME --storage=luks --fs-type=ext4` para adicionar uma conta após conferir o espaço livre. O gerenciamento de contas no Plasma ainda requer testes. Bloquear a tela pode deixar os dados acessíveis. Encerre a sessão e confira `homectl inspect NOME`. Guarde uma cópia criptografada. Sem recuperação, perder a senha pode impedir o acesso definitivamente.

## Atualizações e recuperação

Use o Tuxupdate e evite atualizar o sistema com apt. Dois espaços recebem /usr e as árvores de verificação. O kernel assinado seleciona a versão. Depois de uma atualização, a entrada anterior do systemd-boot permite tentar voltar ao sistema anterior sem reverter arquivos pessoais nem configurações persistentes. O canal público e a recuperação automática aguardam validação.

Intel, AMD, Mesa, drivers livres NVIDIA, Wi-Fi, áudio e impressão exigem testes em equipamentos reais. Não há módulos proprietários NVIDIA. As chaves Secure Boot de fábrica não reconhecem o certificado de teste. Consulte [segurança](docs/security.md) para dados fora da pasta pessoal, [arquitetura](docs/architecture.md) e [compilação e testes de segunda-feira](docs/build.md).

Código original sob [GPL-3.0-or-later](LICENSE). As licenças de terceiros permanecem válidas. [Créditos](branding/CREDITS) para NASA, VibeOS e Tux de Larry Ewing.
