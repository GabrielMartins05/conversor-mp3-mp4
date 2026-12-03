# Conversor MP3/MP4

Converte links do **YouTube, Instagram, Facebook e X/Twitter** em **MP3** (só o áudio) ou **MP4** (vídeo).
Roda no próprio PC e é usado pelo navegador do celular, na mesma rede Wi-Fi, sem anúncios e sem sites de terceiros.

## Requisitos

- Python 3.10+
- [ffmpeg](https://ffmpeg.org/) no PATH
- `pip install -r requirements.txt`

## Como usar

1. Na primeira vez, execute `liberar-celular.bat` **como administrador** para liberar a porta 5000 só para a rede local.
2. Abra `iniciar.bat`. Ele atualiza o yt-dlp e mostra o endereço, algo como `http://192.168.0.x:5000`.
3. Abra esse endereço no celular, cole o link e escolha MP3 ou MP4.

Os arquivos ficam disponíveis por 1 hora e depois são apagados.

## Usar fora de casa (4G)

Com o [Tailscale](https://tailscale.com/download), que é gratuito, o celular acessa o PC de qualquer lugar por uma rede particular. Assim, só os seus aparelhos conseguem abrir o conversor.

1. Instale o Tailscale no PC e no celular e entre com a **mesma conta** nos dois.
2. Execute `liberar-celular.bat` como administrador. Se você já tinha executado antes, execute de novo.
3. Abra o `iniciar.bat`. Ele mostra o endereço "Fora de casa", algo como `http://100.x.x.x:5000`.
4. No celular, deixe o Tailscale ligado e abra esse endereço.

O PC precisa estar ligado com o `iniciar.bat` aberto.

## Observações

- Posts privados ou que exigem login não são baixados.
- Se algum site parar de funcionar, atualize o yt-dlp (o `iniciar.bat` já faz isso).
- Use só para conteúdo que você tem direito de baixar.
