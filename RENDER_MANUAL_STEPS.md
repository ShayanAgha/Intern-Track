# Render Manual Deployment (If Blueprint Fails)

If the blueprint keeps giving errors, follow these manual steps instead:

## Step 1: Create PostgreSQL Database (2 minutes)

1. In Render dashboard, click **"New +"**
2. Select **"PostgreSQL"**
3. Fill in:
   - **Name:** `interntrack-db`
   - **Database:** `interntrack`
   - **User:** `interntrack`
   - **Region:** Oregon (or closest to you)
   - **PostgreSQL Version:** 16
   - **Plan:** Free
4. Click **"Create Database"**
5. Wait ~1 minute for provisioning
6. **Copy the Internal Database URL** (you'll need it later)
   - Format: `postgresql://user:password@hostname:5432/database`

## Step 2: Create Redis Instance (1 minute)

1. Click **"New +"**
2. Select **"Redis"**
3. Fill in:
   - **Name:** `interntrack-redis`
   - **Region:** Oregon (same as database)
   - **Plan:** Free
   - **Maxmemory Policy:** allkeys-lru
4. Click **"Create Redis"**
5. **Copy the Redis URL** (Internal Redis URL)
   - Format: `redis://hostname:6379`

## Step 3: Create Web Service (3 minutes)

1. Click **"New +"**
2. Select **"Web Service"**
3. Click **"Build and deploy from a Git repository"**
4. Connect your GitHub account if not already connected
5. Select repository: **ShayanAgha/Intern-Track**
6. Fill in:
   - **Name:** `interntrack-web`
   - **Region:** Oregon (same as database)
   - **Branch:** main
   - **Runtime:** Docker
   - **Plan:** Free (or Starter for $7/month)
7. **Do NOT click "Create Web Service" yet!**

## Step 4: Set Environment Variables (5 minutes)

Scroll down to **"Environment Variables"** section and add these:

### Copy-Paste These Variables:

```
DJANGO_SETTINGS_MODULE=config.settings.prod
DJANGO_DEBUG=0
DJANGO_HTTPS=1
DJANGO_ALLOWED_HOSTS=*
TIME_ZONE=Asia/Karachi
```

### Generate Secret Key:

1. For `DJANGO_SECRET_KEY`:
   - Click "Generate" button on Render (creates random 50-char string)
   - Or generate yourself and paste

### Database Variables (Extract from Step 1):

From your Internal Database URL: `postgresql://USER:PASSWORD@HOST:5432/DATABASE`

Extract and add:
```
POSTGRES_DB=interntrack
POSTGRES_USER=interntrack
POSTGRES_PASSWORD=<password from URL>
POSTGRES_HOST=<hostname from URL>
POSTGRES_PORT=5432
```

**Example:**
If your URL is: `postgresql://interntrack:AbCd1234XyZ@dpg-abc123-a.oregon-postgres.render.com:5432/interntrack`

Then:
- POSTGRES_USER = `interntrack`
- POSTGRES_PASSWORD = `AbCd1234XyZ`
- POSTGRES_HOST = `dpg-abc123-a.oregon-postgres.render.com`
- POSTGRES_DB = `interntrack`

### Redis Variables (From Step 2):

From your Redis URL: `redis://hostname:6379`

Add:
```
REDIS_URL=<full Redis URL from step 2>
CACHE_REDIS_URL=<same Redis URL>
```

**Example:**
If your Redis URL is: `redis://red-xyz789-a.oregon-redis.render.com:6379`

Then:
- REDIS_URL = `redis://red-xyz789-a.oregon-redis.render.com:6379`
- CACHE_REDIS_URL = `redis://red-xyz789-a.oregon-redis.render.com:6379`

## Step 5: Deploy! (8-10 minutes)

1. Scroll to bottom
2. Click **"Create Web Service"**
3. Wait for deployment:
   - Docker build: ~5 minutes
   - Migration: ~30 seconds
   - Starting: ~30 seconds

Watch the logs for:
```
✓ Database migrations applied
✓ Static files collected
✓ Listening on TCP address 0.0.0.0:8000
```

## Step 6: Create Officer Account (2 minutes)

Once deployment succeeds:

1. In your web service page, click **"Shell"** tab (top menu)
2. Wait for shell to open (~10 seconds)
3. Run:
```bash
python manage.py create_officer --email admin@youruniversity.edu --full-name "Your Name"
```
4. Enter a **strong password** when prompted
5. Confirm password

## Step 7: Access Your App! 🎉

1. Find your URL at top of web service page
   - Format: `https://interntrack-web-xxxx.onrender.com`
2. Click the URL to open
3. Login with the officer account you created
4. **You're live!**

## Optional: Load Demo Data

In the Shell:
```bash
python manage.py seed_demo --force
```

This creates:
- Demo officer, employers, students
- Sample postings and applications
- Password for all: `InternTrack#Demo2026`

## Troubleshooting

### "Database connection error"
- Check POSTGRES_HOST is the **internal** hostname (not external)
- Verify all database variables are correct
- Ensure database and web service are in same region

### "Build failed"
- Check logs for specific error
- Usually dependency or Docker issue
- Try redeploying: Manual Deploy → Clear build cache → Deploy

### "Application failed to start"
- Check logs for Python errors
- Verify DJANGO_SECRET_KEY is set
- Ensure migrations ran successfully

### "502 Bad Gateway"
- Service is still starting (wait 1-2 minutes)
- Check health check is passing
- Look at logs for startup errors

## Cost Summary

**Free Tier:**
- Web: Free (750 hours/month, sleeps after 15 min)
- Database: Free for 90 days
- Redis: Free (25 MB)
- **Total: $0/month**

**Production (Recommended):**
- Web: $7/month (always on, no sleeping)
- Database: $7/month (persistent, backed up)
- Redis: Free (sufficient)
- **Total: $14/month**

## Next Steps

1. ✅ Test all features (login, create company, posting, etc.)
2. ✅ Set custom domain (optional)
3. ✅ Configure university email domain
4. ✅ Upgrade to paid plan when ready for production
5. ✅ Set up monitoring and alerts

---

**Need help?** Check RENDER_DEPLOYMENT.md for detailed troubleshooting.
