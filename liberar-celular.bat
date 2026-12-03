@echo off
REM Rode UMA vez: clique com o botao direito > Executar como administrador.
REM Libera a porta 5000 so para aparelhos da sua rede local (Wi-Fi de casa).
powershell -NoProfile -Command "New-NetFirewallRule -DisplayName 'Conversor MP3/MP4 (porta 5000)' -Direction Inbound -Protocol TCP -LocalPort 5000 -RemoteAddress LocalSubnet -Action Allow -Profile Any"
echo.
echo Pronto! Agora o celular consegue abrir o conversor.
pause
