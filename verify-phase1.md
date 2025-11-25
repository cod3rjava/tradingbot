# Phase 1 Verification Checklist

## Frontend Verification

### 1. Open Browser
Navigate to: **http://localhost:3000**

### 2. Expected Results:
- ✅ Page loads without errors
- ✅ See default Vite + React welcome page
- ✅ No console errors (F12 → Console tab)
- ✅ TailwindCSS is working (check if styles are applied)

### 3. Browser DevTools Check:
- Open DevTools (F12)
- Go to Console tab
- Should see no red errors
- Network tab should show successful requests

---

## Backend Verification

### 1. Health Check
Open: **http://localhost:8000/health**

**Expected Response:**
```json
{
  "status": "healthy"
}
```

### 2. Root Endpoint
Open: **http://localhost:8000/**

**Expected Response:**
```json
{
  "message": "Trading Bot API is running"
}
```

### 3. API Documentation
Open: **http://localhost:8000/docs**

**Expected:**
- ✅ Swagger UI loads
- ✅ See `/` and `/health` endpoints
- ✅ Can test endpoints directly from the UI

### 4. Alternative Docs
Open: **http://localhost:8000/redoc**

**Expected:**
- ✅ ReDoc interface loads
- ✅ Shows API documentation

---

## Docker Verification

### 1. Check Container Status
```bash
docker-compose ps
```

**Expected:**
- Both `tradingbot-frontend` and `tradingbot-backend` should show "Up" status

### 2. Check Logs
```bash
docker-compose logs frontend
docker-compose logs backend
```

**Expected:**
- Frontend: No PostCSS/TailwindCSS errors
- Backend: "Application startup complete" message
- No error messages

### 3. Test from Command Line
```bash
# Test backend health
curl http://localhost:8000/health

# Or on Windows PowerShell:
Invoke-WebRequest -Uri http://localhost:8000/health
```

---

## Quick Test Script

### Windows (PowerShell):
```powershell
# Test Backend
Write-Host "Testing Backend..." -ForegroundColor Green
Invoke-WebRequest -Uri http://localhost:8000/health | Select-Object -ExpandProperty Content
Invoke-WebRequest -Uri http://localhost:8000/ | Select-Object -ExpandProperty Content

# Test Frontend (should return HTML)
Write-Host "`nTesting Frontend..." -ForegroundColor Green
Invoke-WebRequest -Uri http://localhost:3000 | Select-Object StatusCode
```

### Linux/Mac/Git Bash:
```bash
# Test Backend
echo "Testing Backend..."
curl http://localhost:8000/health
curl http://localhost:8000/

# Test Frontend
echo "Testing Frontend..."
curl -I http://localhost:3000
```

---

## ✅ Success Criteria

Phase 1 is successful if:
- ✅ Frontend loads at http://localhost:3000
- ✅ Backend health endpoint returns `{"status": "healthy"}`
- ✅ API docs load at http://localhost:8000/docs
- ✅ No errors in Docker logs
- ✅ Both containers running

---

## 🐛 Troubleshooting

### Frontend not loading?
- Check: `docker-compose logs frontend`
- Verify port 3000 is not in use
- Try: `docker-compose restart frontend`

### Backend not responding?
- Check: `docker-compose logs backend`
- Verify port 8000 is not in use
- Try: `docker-compose restart backend`

### Containers not starting?
- Check: `docker-compose ps`
- Rebuild: `docker-compose up --build`
- Check Docker Desktop is running

