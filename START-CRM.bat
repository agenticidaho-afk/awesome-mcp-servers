@echo off
cd /d "c:\Users\danie\Desktop\Deep dive agent"
echo Starting CRM...
echo.
echo When you see "Chat UI: loaded" below, open in your browser:
echo   http://localhost:8765/chat
echo.
echo Keep this window open. Closing it will stop the server.
echo.
python crm-bridge\src\crm_http.py
if errorlevel 1 (
  echo.
  echo Server stopped or failed. Check the message above.
  pause
)
