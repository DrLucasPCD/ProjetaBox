# ProjetaBox

Jogo remoto do seu Xbox One ou Series X|S direto no Android do projetor HY310X. O app abre em português, aceita o direcional do controle remoto nos menus e começa em 720p nas instalações novas. [Ficha do HY310X](https://www.magcubicbiz.com/product/fhd-1080p-series/hy310x-portable-led-projector/)

Adaptação do XStreaming para o HY310X desenvolvida por @DrLucasPCD. [Perfil no GitHub](https://github.com/DrLucasPCD)

## Instalar e jogar

1. Copie `ProjetaBox.apk` para um pendrive e abra o arquivo no gerenciador de arquivos do projetor. Se o Android pedir, permita que esse gerenciador instale o APK. O app requer Android 8.0 ou superior e inclui ARM de 32 e 64 bits.
2. No Xbox, abra **Configurações › Dispositivos e conexões › Recursos remotos** e ative **Habilitar recursos remotos**. Para o primeiro teste, deixe o Xbox ligado e conecte o console e o projetor ao mesmo roteador. [Guia do Xbox Remote Play](https://www.xbox.com/pt-BR/consoles/remote-play)
3. Pareie o controle do Xbox nas configurações Bluetooth do projetor. Use o controle remoto do projetor ou o controle Xbox para abrir o ProjetaBox e navegar.
4. Selecione **Gerar código para entrar**, escaneie o QR com o celular e siga a página da Microsoft. Use a conta configurada no Xbox. Quando o console aparecer, selecione **Jogar agora**.
5. Se a transmissão travar em Full HD, experimente usar Ethernet no Xbox e Wi-Fi de 5 GHz no projetor. Em **Qualidade** na tela inicial, compare **720p compatível** com **720p menor atraso** no mesmo jogo e na mesma rede. O modo de menor atraso usa o decodificador nativo de baixa latência e desliga a geração de quadros e o FSR ao ser selecionado. A troca do decodificador reabre o app. Se o modo experimental ou o Full HD der tela preta, encerre a transmissão e selecione **720p compatível**. O 1080p continua opcional. No modo nativo, o app dá preferência ao H.264 mais compatível se nenhum codec personalizado foi escolhido. Se a sessão do Xbox conectar, mas duas leituras em 12 segundos confirmarem que nenhum quadro foi decodificado, o app volta à tela inicial com 720p compatível, sem desligar o console. No menu da transmissão, **Tela preta? Voltar para 720p** permite fazer isso manualmente mesmo quando as estatísticas não detectam a tela preta. O Full HD ainda precisa ser testado no HY310X.

O HY310X projeta com resolução nativa de 1080p. A capacidade de decodificar arquivos de vídeo acima disso não altera a resolução projetada. A qualidade da sessão depende da negociação com o Xbox e da rede. [Especificações da Magcubic](https://www.magcubicbiz.com/product/fhd-1080p-series/hy310x-portable-led-projector/)

Para baixar pelo **Downloader**, cole `https://github.com/DrLucasPCD/ProjetaBox/releases/latest/download/ProjetaBox.apk` no campo de endereço do app. [Baixar APK](https://github.com/DrLucasPCD/ProjetaBox/releases/latest/download/ProjetaBox.apk)

Se você já tem o ProjetaBox instalado, abra o APK mais recente e escolha **Atualizar** para aproveitar a sessão e as configurações salvas.

### Atualizações pelo app

A partir da versão 1.0.3, o ProjetaBox consulta as Releases estáveis do GitHub ao abrir. Também é possível usar **Configurações › Buscar atualizações**. Ao escolher **Baixar atualização**, confirme a instalação no Android. Na primeira vez, o Android pode pedir que você autorize instalações pelo ProjetaBox. Após autorizar, volte a **Buscar atualizações**.

Para publicar uma versão que o app reconheça, use uma Release estável com tag `vMAIOR.MENOR.CORREÇÃO` e anexe `ProjetaBox.apk`. O pacote deve usar a chave de assinatura da instalação anterior e um código de versão maior.

## Análise e código-fonte

Usei o REA 6.10.1 com JADX 0.7.1 para inspecionar estaticamente o APK base do XBPlay 4.46. O REA identificou o pacote `com.studio08.xbgamestream`, Android mínimo 7.0 (API 24), 24.056 classes e a integração com GeckoView. O XAPK fornecido traz a biblioteca nativa em um APK separado `config.armeabi_v7a.apk`. No manifest do APK base, a atividade principal declara `LAUNCHER`, sem `LEANBACK_LAUNCHER`. [REA](https://github.com/morluto/rea)

O ProjetaBox usa o cliente de código aberto XStreaming 2.12.1 para login e transmissão. O patch contém a tela inicial, os padrões de qualidade e idioma e a identidade do app. A montagem usa o APK de lançamento como base para os componentes Android e as bibliotecas nativas, recompila a interface e assina o resultado com uma chave própria. [Código-fonte do XStreaming 2.12.1](https://github.com/Geocld/XStreaming/tree/dfc3745beb185d60f0b491f3f051608a0d8d22c8) · [Alterações do ProjetaBox](codigo/projetabox.patch) · [Licença AGPL-3.0](LICENSE)

### Recompilar

Requisitos de build no Mac ou no Linux x86-64. Use Git, Node.js com npm, Python 3, JDK 17 ou mais recente e Android SDK Build Tools 35.0.0 ou mais recente. Aponte `PROJETABOX_BUILD_TOOLS` para o diretório que contém `apksigner` e `zipalign`. Execute `./codigo/compilar.sh` para gerar o APK. A chave de assinatura fica no diretório local `~/.local/share/projetabox/signing`.

A instalação e a sessão de jogo ainda precisam ser verificadas no seu projetor e no seu Xbox.
