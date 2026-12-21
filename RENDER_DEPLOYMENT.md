# Deploy InternTrack on Render.com

**Time:** ~15-20 minutes  
**Cost:** Free tier available (sleeps after 15 min inactivity), or $7/month for database

## Prerequisites

- GitHub account with InternTrack repository
- Render.com account (free) - Sign up at https://render.com

## Step-by-Step Deployment Guide

### Step 1: Create Render Account

1. Go to https://render.com
2. Click **"Get Started"**
3. Sign up with GitHub (recommended) or email
4. Verify your email if needed

### Step 2: Connect GitHub Repository

1. In Render dashboard, click **"New +"** (top right)
2. Select **"Blueprint"**
3. Click **"Connect GitHub"**
4. Authorize Render to access your GitHub
5. Select the repository: **ShayanAgha/Intern-Track**

### Step 3: Deploy Using Blueprint

Render will automatically detect the `render.yaml` file and create:
- ✅ PostgreSQL database (interntrack-db)
- ✅ Redis instance (interntrack-redis)
- ✅ Web service (interntrack-web)

1. Review the blueprint configuration
2. Click **"Apply"**
3. Wait for all services to be created (~2-3 minutes)

### Step 4: Wait for Initial Deployment

The build process will:
1. Pull Docker image from your repository
2. Set up environment variables automatically
3. Run database migrations
4. Collect static files
5. Start the Daphne server

**Initial build takes 5-10 minutes.** Watch the logs in the Render dashboard.

### Step 5: Create Officer Account

Once deployment succeeds:

1. In Render dashboard, go to your **interntrack-web** service
2. Click **"Shell"** tab (top right)
3. Run this command:
   ```bash
   python manage.py create_officer --email admin@youruniversity.edu --full-name "Admin Name"
   ```
4. Enter a strong password when prompted

### Step 6: Access Your Application

1. In the **interntrack-web** service dashboard
2. Find the URL at the top (e.g., `https://interntrack-web-xxxx.onrender.com`)
3. Click it to open your live application
4. Login with the officer account you just created

---

## Manual Deployment (Alternative Method)

If you prefer manual setup or the blueprint doesn't work:

### 1. Create PostgreSQL Database

1. Click **"New +"** → **"PostgreSQL"**
2. Settings:
   - **Name:** `interntrack-db`
   - **Database:** `interntrack`
   - **User:** `interntrack`
   - **Region:** Choose closest to you
   - **Plan:** Free (expires after 90 days) or Starter ($7/month)
3. Click **"Create Database"**
4. Wait for provisioning (~1 minute)
5. **Save** the connection details (Internal Database URL)

### 2. Create Redis Instance

1. Click **"New +"** → **"Redis"**
2. Settings:
   - **Name:** `interntrack-redis`
   - **Region:** Same as database
   - **Plan:** Free (25 MB)
   - **Maxmemory Policy:** allkeys-lru
3. Click **"Create Redis"**
4. **Save** the connection URL

### 3. Create Web Service

1. Click **"New +"** → **"Web Service"**
2. Connect your GitHub repository: **ShayanAgha/Intern-Track**
3. Settings:
   - **Name:** `interntrack-web`
   - **Region:** Same as database
   - **Branch:** `main`
   - **Runtime:** Docker
   - **Plan:** Free (sleeps after inactivity) or Starter ($7/month)
   - **Docker Command:** *(leave default, Dockerfile handles it)*

### 4. Set Environment Variables

In the **Environment** section, add these variables:

| Key | Value |
|---|---|
| `DJANGO_SETTINGS_MODULE` | `config.settings.prod` |
| `DJANGO_SECRET_KEY` | Click "Generate" for random key |
| `DJANGO_DEBUG` | `0` |
| `DJANGO_HTTPS` | `1` |
| `DJANGO_ALLOWED_HOSTS` | `*` (or your domain) |
| `POSTGRES_DB` | `interntrack` |
| `POSTGRES_USER` | `interntrack` |
| `POSTGRES_PASSWORD` | From database connection string |
| `POSTGRES_HOST` | From database connection string (hostname only) |
| `POSTGRES_PORT` | `5432` |
| `REDIS_URL` | Redis connection string from step 2 |
| `CACHE_REDIS_URL` | Same as REDIS_URL |

**To extract database values:**
- Go to your database service
- Copy the **Internal Database URL**: `postgresql://user:password@host:5432/database`
- Extract: host, user, password, database

### 5. Deploy

1. Click **"Create Web Service"**
2. Wait for build and deployment (~5-10 minutes)
3. Watch logs for any errors

---

## Post-Deployment Configuration

### Set Up Custom Domain (Optional)

1. In web service, go to **"Settings"** → **"Custom Domain"**
2. Add your domain (e.g., `interntrack.youruniversity.edu`)
3. Update DNS records as instructed
4. Update `DJANGO_ALLOWED_HOSTS` to include your domain

### Load Demo Data (Optional)

In the Shell:
```bash
python manage.py seed_demo --force
```

### Monitor Application

**Logs:**
- Go to **"Logs"** tab to see real-time logs
- Check for errors during startup

**Health Check:**
- Render automatically monitors `/` endpoint
- Service restarts if unhealthy

### Upgrade to Paid Plan (Recommended for Production)

**Free tier limitations:**
- Web service sleeps after 15 minutes of inactivity (cold start ~30 seconds)
- Database expires after 90 days
- 750 hours/month

**Starter plan ($7/month per service):**
- No sleeping
- Always responsive
- Persistent database
- Background workers support

---

## Troubleshooting

### Build Fails

**Error:** "Docker build failed"
- Check Dockerfile is valid
- Ensure `requirements/base.txt` is accessible
- Review build logs for specific errors

**Solution:**
```bash
# Test locally first
docker build -t test .
docker run test
```

### Database Connection Error

**Error:** "could not connect to server"
- Verify `POSTGRES_HOST` is the internal hostname (not external)
- Check all database env vars are set correctly
- Ensure database is in same region

**Solution:**
- Use Internal Database URL from Render
- Format: `postgresql://user:pass@hostname:5432/db`

### Application Not Starting

**Error:** "Application failed to respond"
- Check logs for Python errors
- Verify migrations ran successfully
- Ensure `DJANGO_SECRET_KEY` is set

**Solution:**
```bash
# In Shell, manually run:
python manage.py migrate
python manage.py collectstatic --noinput
```

### Static Files Not Loading

**Error:** CSS/JS not loading
- Render serves static files via WhiteNoise
- Check `collectstatic` ran during build

**Solution:**
Add to Dockerfile (already done):
```dockerfile
RUN python manage.py collectstatic --noinput
```

### WebSocket Connection Fails

**Error:** "WebSocket closed"
- Render supports WebSockets on all plans
- Ensure Daphne is running (it is by default)
- Check HTTPS is enabled (`DJANGO_HTTPS=1`)

---

## Cost Breakdown

### Free Tier (Good for Testing)
- **Web Service:** Free (750 hours/month, sleeps)
- **PostgreSQL:** Free for 90 days (500 MB)
- **Redis:** Free (25 MB)
- **Total:** $0/month (then database expires)

### Production Setup (Recommended)
- **Web Service:** $7/month (Starter, always on)
- **PostgreSQL:** $7/month (Starter, 1 GB)
- **Redis:** Free (25 MB sufficient)
- **Total:** $14/month

### Scaling Up
- Web: $25/month (Pro, 2 GB RAM)
- Database: $20/month (Standard, 10 GB)
- Redis: $10/month (Starter, 100 MB)

---

## Maintenance

### View Logs
```bash
# In Render dashboard → Logs tab
# Or use Render CLI:
render logs -s interntrack-web
```

### Database Backups
- Starter plan: Daily automatic backups (7 days retention)
- Pro plan: Continuous backups (30 days retention)

### Manual Backup
```bash
# In database Shell:
pg_dump interntrack > backup.sql
```

### Update Application

**Method 1: Auto-deploy (Recommended)**
1. Push changes to GitHub main branch
2. Render auto-deploys in ~5 minutes

**Method 2: Manual deploy**
1. In web service → **"Manual Deploy"**
2. Select branch and click **"Deploy"**

---

## Security Checklist

Before going live:

- [ ] Change default passwords
- [ ] Set strong `DJANGO_SECRET_KEY` (use Render's generator)
- [ ] Set `DJANGO_ALLOWED_HOSTS` to your domain only
- [ ] Enable `DJANGO_HTTPS=1`
- [ ] Restrict `ALLOWED_STUDENT_EMAIL_DOMAIN` to your university
- [ ] Review environment variables (no hardcoded secrets)
- [ ] Set up custom domain with SSL
- [ ] Enable database backups (Starter plan or higher)
- [ ] Monitor logs regularly

---

## Support

**Render Documentation:** https://render.com/docs  
**InternTrack Issues:** https://github.com/ShayanAgha/Intern-Track/issues

---

## Quick Reference Commands

```bash
# Create officer account
python manage.py create_officer --email admin@edu --full-name "Name"

# Load demo data
python manage.py seed_demo --force

# Run migrations
python manage.py migrate

# Check deployment
python manage.py check --deploy

# View Django version
python --version
django-admin --version

# Test database connection
python manage.py dbshell
```

---

## Next Steps After Deployment

1. ✅ Create officer account
2. ✅ Login and test all features
3. ✅ Create test student/employer accounts
4. ✅ Set up custom domain (optional)
5. ✅ Configure university email domain restriction
6. ✅ Train users (placement officers, employers)
7. ✅ Monitor logs for first few days
8. ✅ Upgrade to paid plan when ready for production

**Your InternTrack instance is now live! 🎉**
