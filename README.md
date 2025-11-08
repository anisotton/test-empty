# Live 24h YouTube com vídeos do Google Drive

Projeto em Python que:
1. Lista vídeos em uma pasta do Google Drive (compartilhada com uma Service Account).
2. Faz download (cache) local dos arquivos de vídeo.
3. Envia cada vídeo em sequência para uma live contínua no YouTube via RTMP.
4. Recomeça a playlist indefinidamente, incluindo novos vídeos adicionados à pasta.

## Requisitos
- Python 3.10+
- ffmpeg instalado e disponível no PATH
- Chave de Service Account com acesso de leitura à pasta do Drive
- Chave de stream (stream key) de uma live configurada no YouTube

## Configuração
1. Crie/obtenha um arquivo de credenciais de Service Account (JSON) e compartilhe a pasta do Drive com o e-mail da conta.
2. Copie `.env.example` para `.env` e preencha:
```
DRIVE_FOLDER_ID=xxxxxxxxxxxxxxxxxx
YT_STREAM_URL=rtmp://a.rtmp.youtube.com/live2/SEU_STREAM_KEY
DOWNLOAD_DIR=videos
REFRESH_INTERVAL_SECONDS=300
VIDEO_ORDER=created_time
GOOGLE_APPLICATION_CREDENTIALS=service_account.json
```
3. Coloque o arquivo `service_account.json` na raiz do projeto.
4. Instale dependências:
```
pip install -r requirements.txt
```
5. Teste listagem rápida (opcional):
```
python src/streamer.py
```

## Execução
Inicie o script antes de iniciar a live no painel do YouTube (ou com live já planejada):
```
python src/streamer.py
```
O script:
- Transcodifica cada vídeo para H.264 + AAC com parâmetros simplificados.
- Usa `ffmpeg -re` para enviar em tempo real.
- Após todos os vídeos, faz refresh e recomeça.

## Observações Importantes
- Pequenas quedas entre vídeos podem ocorrer (reconexão do ffmpeg). Para transição perfeita, seria necessário montar um concat demuxer contínuo ou usar um único processo com pipe/playlist dinâmica.
- Garanta que os vídeos tenham codecs compatíveis (o script força transcodificação uniforme).
- YouTube pode encerrar a live se houver intervalos longos sem sinal.
- Para atualizar a playlist sem reiniciar, basta adicionar novos vídeos à pasta; serão incluídos no próximo ciclo.
- Ajuste bitrate conforme sua largura de banda.

## Melhorias Futuras (ideias)
- Geração de arquivo concat e uso de `-stream_loop -1` em conteúdo único.
- Inserção de overlays (logo, horário) com filtros do ffmpeg.
- Monitoramento via API do YouTube (criar broadcast automaticamente).
- Cache/limpeza automática de vídeos antigos.

## Licença
Uso livre. Respeite termos de serviço do Google e YouTube. Você é responsável pelo conteúdo transmitido.
