import { Link, NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import { useCart } from "../../context/CartContext";

// The header reads the identity and the cart from their contexts: the name of the person, Salir, and the counter.
export default function Header() {
  const { user, isAuthenticated, logout } = useAuth();
  const { count } = useCart();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate("/");
  }

  return (
    <header className="topbar">
      <Link to="/" className="brand">
        Tienda Tecsup
      </Link>
      <nav>
        <NavLink to="/" end>
          Catálogo
        </NavLink>
        {isAuthenticated && <NavLink to="/mis-pedidos">Mis pedidos</NavLink>}
        {user?.is_staff && <NavLink to="/productos/nuevo">Nuevo producto</NavLink>}
        <NavLink to="/carrito" aria-label={`Carrito, ${count} artículos`}>
          Carrito <span className="cart-count">{count}</span>
        </NavLink>
        {isAuthenticated ? (
          <span className="session">
            <span className="session-name">Hola, {user.first_name || user.username}</span>
            <button type="button" className="btn btn-secondary btn-sm" onClick={handleLogout}>
              Salir
            </button>
          </span>
        ) : (
          <NavLink to="/ingresar">Ingresar</NavLink>
        )}
      </nav>
    </header>
  );
}
