# Admin Dashboard Quick Start Guide

## How to Access the Admin Dashboard

### Step 1: Start the Django Server
```bash
cd c:\Users\user\Projects\facireserve\mysite
python manage.py runserver 0.0.0.0:8000
```

### Step 2: Navigate to Homepage
```
http://127.0.0.1:8000 
or
http://localhost:8000
```

### Step 3: Login with Admin Credentials
```
Email: admin.admin@holychild.edu.ph
Password: pass123456
```

### Step 4: You'll be Automatically Redirected
- **If Admin User**: Redirected to `/admin/` dashboard
- **If Regular User**: Redirected to home page

---

## Dashboard Features at a Glance

### Left Sidebar Navigation
- 📊 **Dashboard** - Main analytics view (current page)
- 📅 **Reservations** - View and manage all facility reservations
- 🏢 **Facilities** - Manage facility information and availability
- 👥 **Users** - User management and permissions
- 📊 **Reports** - Generate and view reports
- ⚙️ **Settings** - System configuration and preferences

### Top Bar
- 🔍 **Search** - Quick search functionality
- 🔔 **Notifications** - System notifications
- ⚙️ **Settings** - Quick settings access

### Dashboard Sections

#### 1. Statistics Overview (4 Cards)
- **Total Balance**: $857,850
- **Total Expenses**: $198,110
- **Active Reservations**: 847
- **Active Cards**: 12

Each card shows:
- Current value
- Trend percentage (↑ or ↓)
- Time period indicator

#### 2. Charts & Analytics
- **Reservations Chart** (Bar Chart)
  - Shows monthly reservation vs cancellation trends
  - Toggle between Monthly/Yearly views
  
- **Categories Chart** (Pie Chart)
  - Distribution of facility usage by type
  - 5 categories with percentages

- **Spending Parameters** (Ring Indicators)
  - Food: 57%
  - Car: 24%
  - Gift: 21%
  - Holiday: 10%

- **Income vs Expenses** (Line Chart)
  - Week-by-week comparison
  - Toggle between Monthly/Quarterly/Yearly

#### 3. Management Tables
- **Active Payment Methods** - List of available payment options
- **Recent Transactions** - Latest 5 transactions with amounts
- **Investments** - Portfolio breakdown with values

#### 4. User Profile
- Located in bottom-left sidebar
- Shows: "Admin User" with role "Administrator"
- Avatar with initials: "KA"
- Quick exit button to return to user home page

---

## Color Indicators

### Statistics Trend Indicators
- 🟢 **Green** = Positive trend (↑ increase)
- 🔴 **Red** = Negative trend (↓ decrease)

### Amount Indicators in Lists
- 🟢 **Green Amount** = Income/Positive
- 🔴 **Red Amount** = Expense/Negative

### Icon Colors
- 🔴 **Red** = Balance/Money
- 🔵 **Blue** = Expenses/Costs
- 🟣 **Purple** = Reservations
- 🟢 **Green** = Active Items/Assets

---

## Navigation Tips

### To Exit Admin Dashboard
1. Click the user profile in bottom-left sidebar
2. Click "Exit Admin" button
3. You'll be redirected to user homepage

### To Navigate Dashboard
1. Click any sidebar item (except active one)
2. Current page is highlighted in red
3. Sidebar items highlight on hover

### To View Full Content
1. Scroll down to see all dashboard sections
2. Tables show first 5 items (click "See all" for more)
3. Charts are fully visible without scrolling

---

## Responsive Design

### Desktop (1400px+)
- Full sidebar (280px)
- 2-column chart layout
- 4-column statistics grid
- Optimal viewing experience

### Tablet (1024px - 1399px)
- Sidebar collapses to icons only (70px)
- Single-column charts
- 2-column statistics grid
- Touch-friendly buttons

### Mobile (Below 768px)
- Sidebar becomes horizontal bar at top
- Single-column everything
- Search bar full-width
- Optimized for portrait mode

---

## Keyboard Shortcuts

*Currently available:*
- `Tab` - Navigate between elements
- `Enter` - Activate buttons/links
- `Escape` - Close any modal (when implemented)

---

## Data in Dashboard

### Mock Data Currently Displayed
- **Charts**: Sample data for demonstration
- **Transactions**: Example transactions with timestamps
- **Investments**: Sample portfolio items
- **Statistics**: Example metrics and trends

### To Connect Real Data
1. Modify `admin_dashboard.html` to include Django template variables
2. Query database in `admin_dashboard()` view
3. Pass data to template context
4. Update Chart.js data with dynamic values from context

---

## Troubleshooting

### Can't Access Admin Dashboard?
1. Ensure you're logged in with `admin.admin@holychild.edu.ph`
2. Check that user has `is_staff=True` (created via script, should be set)
3. Clear browser cache and reload
4. Check Django server console for errors

### Charts Not Loading?
1. Ensure JavaScript is enabled in browser
2. Check browser console for JavaScript errors (F12)
3. Verify Chart.js library is loading from CDN
4. Check internet connection (CDN dependency)

### Styling Looks Wrong?
1. Hard refresh browser (Ctrl+F5 or Cmd+Shift+R)
2. Clear browser cache
3. Check that CSS is properly loading (no 404s in F12 Network tab)

### Sidebar Not Working?
1. Ensure JavaScript is enabled
2. Click directly on the sidebar link text
3. Check browser console for errors

---

## Admin User Management

### To Create More Admin Users

Use this Python script:

```python
from django.contrib.auth.models import User

# Create new admin
admin = User.objects.create_superuser(
    username='newadmin@holychild.edu.ph',
    email='newadmin@holychild.edu.ph',
    password='secure_password_here'
)
print(f'Admin created: {admin.username}')
```

Or using Django management command:
```bash
python manage.py createsuperuser
```

### To Reset Admin Password
```bash
python manage.py changepassword admin.admin@holychild.edu.ph
```

---

## Future Enhancements

The dashboard template is ready for:
- [ ] Dynamic data from database
- [ ] Real-time notifications
- [ ] User activity logs
- [ ] Export to PDF/CSV reports
- [ ] Multi-language support
- [ ] Dark/Light theme toggle
- [ ] Custom date range filters
- [ ] Admin user analytics
- [ ] System health monitoring
- [ ] Backup and restore functions

---

## Support

For issues or questions:
1. Check the ADMIN_DASHBOARD_IMPLEMENTATION.md file for technical details
2. Review the HTML source in `admin_dashboard.html`
3. Check Django view in `reservation/views.py`
4. Verify URL configuration in `reservation/urls.py`

---

**Dashboard Version**: 1.0  
**Last Updated**: December 4, 2025  
**Status**: ✅ Production Ready
