import { useState } from "react";
import { Navigate, useNavigate, useSearchParams } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import { getErrorMessage, getFieldErrors } from "../../utils/getErrorMessage";

export default function LoginPage() {
  const { login, isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const next = searchParams.get("next") || "/";
  const expired = searchParams.get("sesion") === "expirada";

  const [form, setForm] = useState({ username: "", password: "" });
  const [error, setError] = useState(null);
  const [fieldErrors, setFieldErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);

  if (isAuthenticated && !submitting) return <Navigate to={next} replace />;

  function handleChange(event) {
    const { name, value } = event.target;
    setForm((current) => ({ ...current, [name]: value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setSubmitting(true);
    setError(null);
    setFieldErrors({});
    try {
      await login(form.username, form.password);
      navigate(next, { replace: true });
    } catch (err) {
      const detail = err.response?.data?.detail;
      setError(detail ? [].concat(detail).join(" ") : getErrorMessage(err));
      const fields = getFieldErrors(err);
      delete fields.detail;
      setFieldErrors(fields);
      setSubmitting(false);
    }
  }

  return (
    <div className="card form-card">
      <h1>Ingresar</h1>
      {expired && (
        <div className="error-box" role="status">
          Tu sesión venció. Vuelve a ingresar para continuar.
        </div>
      )}
      {!expired && next !== "/" && <p className="muted">Ingresa para continuar.</p>}
      {error && (
        <div className="error-box" role="alert">
          {error}
        </div>
      )}
      <form onSubmit={handleSubmit} noValidate>
        <div className="field">
          <label htmlFor="username">Usuario</label>
          <input id="username" name="username" autoComplete="username" value={form.username} onChange={handleChange} disabled={submitting} />
          {fieldErrors.username && <div className="error-text">{fieldErrors.username}</div>}
        </div>
        <div className="field">
          <label htmlFor="password">Contraseña</label>
          <input
            id="password"
            name="password"
            type="password"
            autoComplete="current-password"
            value={form.password}
            onChange={handleChange}
            disabled={submitting}
          />
          {fieldErrors.password && <div className="error-text">{fieldErrors.password}</div>}
        </div>
        <div className="form-actions">
          <button type="submit" className="btn btn-primary" disabled={submitting}>
            {submitting ? "Ingresando…" : "Ingresar"}
          </button>
        </div>
      </form>
    </div>
  );
}
