import React, { useState } from 'react';
import { Outlet, useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { Sidebar } from './Sidebar';
import { Button } from './ui/button';
import { Sheet, SheetContent, SheetTrigger } from './ui/sheet';
import { 
  Menu, 
  LayoutDashboard, 
  FolderHeart, 
  Tags, 
  Users, 
  FileText, 
  Settings,
  LogOut,
  Shield,
  Heart
} from 'lucide-react';
import { Separator } from './ui/separator';

const LOGO_URL = 'https://customer-assets.emergentagent.com/job_6b5f0cdb-4099-4481-87d4-98ff0960a6dd/artifacts/s9y35ukc_knots-logo.png';

export const Layout = () => {
  const { user, logout, isLeader } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const menuItems = [
    { path: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { path: '/projects', label: 'Projects', icon: FolderHeart },
    { path: '/invitations', label: 'Invitations', icon: Heart },
  ];

  const leaderMenuItems = [
    { path: '/categories', label: 'Categories', icon: Tags },
    { path: '/users', label: 'Users', icon: Users },
    { path: '/logs', label: 'System Logs', icon: FileText },
  ];

  return (
    <div className="flex h-screen overflow-hidden bg-cream" data-testid="app-layout">
      {/* Desktop Sidebar */}
      <Sidebar />

      {/* Main Content */}
      <main className="flex-1 flex flex-col overflow-hidden relative">
        {/* Mobile Header */}
        <header className="md:hidden flex items-center justify-between p-4 bg-white border-b border-warm-grey">
          <img src={LOGO_URL} alt="Knots" className="h-8 w-auto" />
          <Sheet open={mobileOpen} onOpenChange={setMobileOpen}>
            <SheetTrigger asChild>
              <Button variant="ghost" size="icon" data-testid="mobile-menu-button">
                <Menu className="w-6 h-6" />
              </Button>
            </SheetTrigger>
            <SheetContent side="left" className="w-64 p-0 bg-white">
              <div className="p-6">
                <img src={LOGO_URL} alt="Knots" className="h-10 w-auto" />
              </div>
              <Separator className="bg-warm-grey/50" />
              <nav className="p-4 space-y-1">
                {menuItems.map((item) => (
                  <Link
                    key={item.path}
                    to={item.path}
                    onClick={() => setMobileOpen(false)}
                    className="flex items-center gap-3 px-4 py-3 rounded-md font-body text-sm text-muted-foreground hover:bg-cream hover:text-foreground transition-all"
                  >
                    <item.icon className="w-5 h-5" />
                    <span>{item.label}</span>
                  </Link>
                ))}
                {isLeader() && (
                  <>
                    <div className="pt-4 pb-2">
                      <span className="px-4 text-xs font-bold uppercase tracking-widest text-muted-foreground flex items-center gap-2">
                        <Shield className="w-3 h-3" />
                        Admin
                      </span>
                    </div>
                    {leaderMenuItems.map((item) => (
                      <Link
                        key={item.path}
                        to={item.path}
                        onClick={() => setMobileOpen(false)}
                        className="flex items-center gap-3 px-4 py-3 rounded-md font-body text-sm text-muted-foreground hover:bg-cream hover:text-foreground transition-all"
                      >
                        <item.icon className="w-5 h-5" />
                        <span>{item.label}</span>
                      </Link>
                    ))}
                  </>
                )}
              </nav>
              <Separator className="bg-warm-grey/50" />
              <div className="p-4 space-y-3">
                <Link
                  to="/profile"
                  onClick={() => setMobileOpen(false)}
                  className="flex items-center gap-3 px-4 py-3 rounded-md font-body text-sm text-muted-foreground hover:bg-cream hover:text-foreground transition-all"
                >
                  <Settings className="w-5 h-5" />
                  <span>Profile</span>
                </Link>
                <div className="px-4 py-2">
                  <p className="font-body text-sm font-medium">{user?.full_name}</p>
                  <p className="font-body text-xs text-muted-foreground">{user?.email}</p>
                </div>
                <Button
                  variant="ghost"
                  onClick={handleLogout}
                  className="w-full justify-start text-muted-foreground hover:text-destructive"
                >
                  <LogOut className="w-5 h-5 mr-3" />
                  Sign Out
                </Button>
              </div>
            </SheetContent>
          </Sheet>
        </header>

        {/* Content Area */}
        <div className="flex-1 overflow-y-auto p-6 md:p-10 scroll-smooth">
          <Outlet />
        </div>
      </main>
    </div>
  );
};

export default Layout;
