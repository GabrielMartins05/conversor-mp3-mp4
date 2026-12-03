@echo off
REM Rode UMA vez: clique com o botao direito > Executar como administrador.
REM Libera a porta 5000 so para o Wi-Fi de casa e para os seus aparelhos no Tailscale.
powershell -NoProfile -Command "Remove-NetFirewallRule -DisplayName 'Conversor MP3/MP4 (porta 5000)' -ErrorAction SilentlyContinue; New-NetFirewallRule -DisplayName 'Conversor MP3/MP4 (porta 5000)' -Direction Inbound -Protocol TCP -LocalPort 5000 -RemoteAddress LocalSubnet,100.64.0.0/10 -Action Allow -Profile Any"
echo.
echo Pronto! Agora o celular consegue abrir o conversor.
pause
