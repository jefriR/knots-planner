import React, { createContext, useContext, useState, useEffect } from 'react';
import { getMe } from '../lib/api';

const AuthContext = createContext(null);

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return context;
};

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    checkAuth();
  }, []);

  const checkAuth = async () => {
    const token = localStorage.getItem('knots_token');
    const savedUser = localStorage.getItem('knots_user');
    
    if (token && savedUser) {
      try {
        const response = await getMe();
        setUser(response.data);
      } catch (error) {
        localStorage.removeItem('knots_token');
        localStorage.removeItem('knots_user');
        setUser(null);
      }
    }
    setLoading(false);
  };

  const loginUser = (token, userData) => {
    localStorage.setItem('knots_token', token);
    localStorage.setItem('knots_user', JSON.stringify(userData));
    setUser(userData);
  };

  const logout = () => {
    localStorage.removeItem('knots_token');
    localStorage.removeItem('knots_user');
    setUser(null);
  };

  const isLeader = () => user?.role === 'leader';

  return (
    <AuthContext.Provider value={{ user, loading, loginUser, logout, isLeader, checkAuth }}>
      {children}
    </AuthContext.Provider>
  );
};
