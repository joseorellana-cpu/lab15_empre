import { useEffect } from "react";
import { Link, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import Header from "./components/Header/Header";
import RequireAuth from "./components/RequireAuth/RequireAuth";
import CartPage from "./pages/CartPage/CartPage";
import CatalogPage from "./pages/CatalogPage/CatalogPage";
import LoginPage from "./pages/LoginPage/LoginPage";
import MyOrdersPage from "./pages/MyOrdersPage/MyOrdersPage";
import ProductDetailPage from "./pages/ProductDetailPage/ProductDetailPage";
import ProductFormPage from "./pages/ProductFormPage/ProductFormPage";
import { useAuth } from "./context/AuthContext";
import { setSessionExpiredHandler } from "./services/apiClient";

// The screens of the store: catalog, detail, cart, login and my orders. "Mis pedidos" and the catalog
// management need an identity (RequireAuth); the server protects the same resources with IsAuthenticated.
export default function App() {
  const { logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  // The refresh token expired or was rejected: end the session and send the person to the login.
  useEffect(() => {
    setSessionExpiredHandler(() => {
      logout();
      navigate(`/ingresar?sesion=expirada&next=${encodeURIComponent(location.pathname)}`, { replace: true });
    });
    return () => setSessionExpiredHandler(null);
  }, [logout, navigate, location.pathname]);

  return (
    <>
      <Header />
      <main className="container">
        <Routes>
          <Route path="/" element={<CatalogPage />} />
          <Route path="/productos/nuevo" element={<RequireAuth><ProductFormPage /></RequireAuth>} />
          <Route path="/productos/:id/editar" element={<RequireAuth><ProductFormPage /></RequireAuth>} />
          <Route path="/productos/:id" element={<ProductDetailPage />} />
          <Route path="/carrito" element={<CartPage />} />
          <Route path="/ingresar" element={<LoginPage />} />
          <Route path="/mis-pedidos" element={<RequireAuth><MyOrdersPage /></RequireAuth>} />
          <Route
            path="*"
            element={
              <p className="empty">
                Página no encontrada. <Link to="/">Ir al catálogo</Link>
              </p>
            }
          />
        </Routes>
      </main>
    </>
  );
}
