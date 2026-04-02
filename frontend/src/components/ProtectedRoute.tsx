// filepath: src/components/ProtectedRoute.tsx

import React from "react";
import { Navigate } from "react-router-dom";

interface ProtectedRouteProps {
  children: React.JSX.Element;
}

export default function ProtectedRoute({ children }: ProtectedRouteProps) {
  // Example: check if JWT token exists
  const token = localStorage.getItem("authToken");

  if (!token) {
    // Redirect to login if not authenticated
    return <Navigate to="/login" replace />;
  }

  return children;
}

