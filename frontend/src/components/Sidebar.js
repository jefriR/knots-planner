import React from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { 
  LayoutDashboard, 
  FolderHeart, 
  Tags, 
  Users, 
  FileText, 
  Settings,
  LogOut,
  Shield,
  ChevronRight,
  Heart
} from 'lucide-react';
import { Button } from './ui/button';
import { Separator } from './ui/separator';

const LOGO_URL = 'https://customer-assets.emergentagent.com/job_6b5f0cdb-4099-4481-87d4-98ff0960a6dd/artifacts/s9y35ukc_knots-logo.png';

export const Sidebar = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const { user, logout, isLeader } = useAuth();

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

  const isActive = (path) => {
    if (path === '/dashboard') return location.pathname === '/dashboard';
    return location.pathname.startsWith(path);
  };

  return (
    <aside 
      className="hidden md:flex flex-col w-64 bg-white border-r border-warm-grey h-full"
      data-testid="sidebar"
    >
      {/* Logo */}
      <div className="p-6 flex items-center gap-3">
        <img 
          src={LOGO_URL} 
          alt="Knots" 
          className="h-10 w-auto object-contain"
          data-testid="sidebar-logo"
        />
      </div>

      <Separator className="bg-warm-grey/50" />

      {/* Navigation */}
      <nav className="flex-1 p-4 space-y-1">
        {menuItems.map((item) => (
          <Link
            key={item.path}
            to={item.path}
            data-testid={`nav-${item.label.toLowerCase()}`}
            className={`flex items-center gap-3 px-4 py-3 rounded-md font-body text-sm transition-all duration-200 group ${
              isActive(item.path)
                ? 'bg-imperial/10 text-imperial font-medium'
                : 'text-muted-foreground hover:bg-cream hover:text-foreground'
            }`}
          >
            <item.icon className={`w-5 h-5 ${isActive(item.path) ? 'text-imperial' : ''}`} />
            <span>{item.label}</span>
            {isActive(item.path) && (
              <ChevronRight className="w-4 h-4 ml-auto text-imperial" />
            )}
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
                data-testid={`nav-${item.label.toLowerCase().replace(' ', '-')}`}
                className={`flex items-center gap-3 px-4 py-3 rounded-md font-body text-sm transition-all duration-200 group ${
                  isActive(item.path)
                    ? 'bg-imperial/10 text-imperial font-medium'
                    : 'text-muted-foreground hover:bg-cream hover:text-foreground'
                }`}
              >
                <item.icon className={`w-5 h-5 ${isActive(item.path) ? 'text-imperial' : ''}`} />
                <span>{item.label}</span>
                {isActive(item.path) && (
                  <ChevronRight className="w-4 h-4 ml-auto text-imperial" />
                )}
              </Link>
            ))}
          </>
        )}
      </nav>

      <Separator className="bg-warm-grey/50" />

      {/* User Section */}
      <div className="p-4 space-y-3">
        <Link
          to="/profile"
          data-testid="nav-profile"
          className={`flex items-center gap-3 px-4 py-3 rounded-md font-body text-sm transition-all duration-200 ${
            isActive('/profile')
              ? 'bg-imperial/10 text-imperial font-medium'
              : 'text-muted-foreground hover:bg-cream hover:text-foreground'
          }`}
        >
          <Settings className="w-5 h-5" />
          <span>Profile</span>
        </Link>

        <div className="px-4 py-2">
          <p className="font-body text-sm font-medium text-foreground truncate">
            {user?.full_name}
          </p>
          <p className="font-body text-xs text-muted-foreground truncate">
            {user?.email}
          </p>
          <span className={`inline-block mt-1 px-2 py-0.5 text-xs font-medium rounded-full ${
            user?.role === 'leader' 
              ? 'bg-gold/10 text-gold border border-gold/30' 
              : 'bg-imperial/10 text-imperial border border-imperial/30'
          }`}>
            {user?.role === 'leader' ? 'Leader' : 'Client'}
          </span>
        </div>

        <Button
          variant="ghost"
          onClick={handleLogout}
          className="w-full justify-start text-muted-foreground hover:text-destructive hover:bg-destructive/10"
          data-testid="logout-button"
        >
          <LogOut className="w-5 h-5 mr-3" />
          Sign Out
        </Button>
      </div>
    </aside>
  );
};

export default Sidebar;
