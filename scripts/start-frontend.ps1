# Start the Next.js frontend
# Usage: powershell -File scripts\start-frontend.ps1

Push-Location ..\frontend
npm install
npm run dev
Pop-Location
