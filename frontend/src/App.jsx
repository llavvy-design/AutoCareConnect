
import { useEffect, useState } from 'react';
import {
  ArrowRight,
  CalendarDays,
  CarFront,
  ChevronDown,
  Clock3,
  Menu,
  ShieldCheck,
  Smartphone,
  UserRound,
  UserRoundPlus,
  Wrench,
  X,
  Play,
  Gauge,
  CircleCheck,
} from 'lucide-react';
import { checkBackendConnection } from './services/api';
import './App.css';

const services = [
  {
    name: 'General Maintenance',
    description: 'Keep your vehicle performing at its best.',
    icon: Wrench,
  },
  {
    name: 'Engine Diagnostics',
    description: 'Identify problems before they become costly.',
    icon: Gauge,
  },
  {
    name: 'Brake & Suspension',
    description: 'Reliable repairs for a safer drive.',
    icon: ShieldCheck,
  },
];

const benefits = [
  {
    title: 'Professional Service',
    description: 'Qualified and experienced mechanics',
    icon: Wrench,
    color: 'orange',
  },
  {
    title: 'M-Pesa Payments',
    description: 'Secure and convenient payments',
    icon: Smartphone,
    color: 'blue',
  },
  {
    title: 'Real-time Tracking',
    description: "Stay updated on your vehicle's progress",
    icon: Clock3,
    color: 'green',
  },
  {
    title: 'Trusted & Transparent',
    description: 'Clear estimates and service history',
    icon: ShieldCheck,
    color: 'purple',
  },
];

function App() {
  const [backend, setBackend] = useState({
    loading: true,
    connected: false,
    message: '',
  });

  const [authPanel, setAuthPanel] = useState(null);
  const [mobileMenu, setMobileMenu] = useState(false);
  const [serviceMenu, setServiceMenu] = useState(false);
  const [booking, setBooking] = useState({
    service: '',
    date: '',
    registration: '',
  });

  useEffect(() => {
    let active = true;

    checkBackendConnection()
      .then((data) => {
        if (active) {
          setBackend({
            loading: false,
            connected: data.success,
            message: data.message,
          });
        }
      })
      .catch(() => {
        if (active) {
          setBackend({
            loading: false,
            connected: false,
            message: 'Backend connection unavailable',
          });
        }
      });

    return () => {
      active = false;
    };
  }, []);

  const updateBooking = (event) => {
    const { name, value } = event.target;

    setBooking((current) => ({
      ...current,
      [name]: value,
    }));
  };

  const handleBooking = (event) => {
    event.preventDefault();

    if (!booking.service || !booking.date || !booking.registration.trim()) {
      window.alert('Please complete all booking details.');
      return;
    }

    setAuthPanel('register');
  };

  const openAuth = (type) => {
    setAuthPanel(type);
    setMobileMenu(false);
  };

  return (
    <main className="app-shell">
      <header className="site-header">
        <a href="#home" className="brand">
          <div className="brand-symbol">
            <CarFront size={39} strokeWidth={1.8} />
            <Wrench className="brand-tool" size={19} />
          </div>

          <div className="brand-copy">
            <span className="brand-name">
              AutoCare <span>Connect</span>
            </span>
            <span className="brand-tagline">Book · Service · Track · Pay</span>
          </div>
        </a>

        <div className="header-divider" />

        <button
          className="mobile-menu-toggle"
          onClick={() => setMobileMenu(!mobileMenu)}
          aria-label="Toggle navigation"
        >
          {mobileMenu ? <X size={21} /> : <Menu size={21} />}
        </button>

        <nav className={`main-navigation ${mobileMenu ? 'navigation-open' : ''}`}>
          <a className="nav-link active" href="#home" onClick={() => setMobileMenu(false)}>
            Home
          </a>

          <div className="nav-dropdown">
            <button
              className="nav-link dropdown-trigger"
              onClick={() => setServiceMenu(!serviceMenu)}
            >
              Services <ChevronDown size={16} />
            </button>

            {serviceMenu && (
              <div className="dropdown-menu">
                {services.map((service) => (
                  <a
                    href="#services"
                    key={service.name}
                    onClick={() => {
                      setServiceMenu(false);
                      setMobileMenu(false);
                    }}
                  >
                    {service.name}
                  </a>
                ))}
              </div>
            )}
          </div>

          <a className="nav-link" href="#how-it-works" onClick={() => setMobileMenu(false)}>
            How It Works
          </a>

          <a className="nav-link" href="#about" onClick={() => setMobileMenu(false)}>
            About Us
          </a>

          <a className="nav-link" href="#contact" onClick={() => setMobileMenu(false)}>
            Contact
          </a>
        </nav>

        <div className="header-actions">
          <button className="login-button" onClick={() => openAuth('login')}>
            <UserRound size={18} />
            Login
          </button>

          <button className="register-button" onClick={() => openAuth('register')}>
            <UserRoundPlus size={18} />
            Create Account
          </button>
        </div>
      </header>

      <section className="hero-section" id="home">
        <div className="hero-image" />

        <div className="hero-shade" />

        <div className="hero-content">
          <div className="hero-eyebrow">
            <span className="eyebrow-line" />
            VEHICLE CARE, REIMAGINED
          </div>

          <h1>
            Reliable Vehicle
            <br />
            Service, <span>Made Simple.</span>
          </h1>

          <p>
            Book a service, get an estimate, pay with M-Pesa
            and track your vehicle's progress — all in one place.
          </p>

          <div className="hero-actions">
            <button className="primary-cta" onClick={() => openAuth('register')}>
              <CalendarDays size={19} />
              Book a Service
            </button>

            <a className="secondary-cta" href="#how-it-works">
              <Play size={17} />
              Learn More
            </a>
          </div>

          <div className="hero-trust">
            <CircleCheck size={15} />
            A more transparent way to care for your vehicle
          </div>
        </div>

        <div className="booking-card">
          <div className="booking-heading">
            <CalendarDays size={26} />
            <h2>Quick Service Booking</h2>
          </div>

          <form onSubmit={handleBooking} className="booking-form">
            <label className="booking-field">
              <CarFront size={20} />
              <select
                name="service"
                value={booking.service}
                onChange={updateBooking}
                required
              >
                <option value="">Select Service</option>
                <option value="General Maintenance">General Maintenance</option>
                <option value="Engine Diagnostics">Engine Diagnostics</option>
                <option value="Brake & Suspension">Brake & Suspension</option>
                <option value="Electrical Repairs">Electrical Repairs</option>
                <option value="Bodywork">Bodywork</option>
              </select>
              <ChevronDown size={17} className="field-chevron" />
            </label>

            <label className="booking-field">
              <CalendarDays size={20} />
              <input
                type="date"
                name="date"
                value={booking.date}
                onChange={updateBooking}
                min={new Date().toLocaleDateString('en-CA')}
                required
                aria-label="Preferred service date"
              />
            </label>

            <label className="booking-field">
              <CarFront size={20} />
              <input
                type="text"
                name="registration"
                value={booking.registration}
                onChange={updateBooking}
                placeholder="Vehicle Registration (e.g. KCD 123A)"
                required
              />
            </label>

            <button className="availability-button" type="submit">
              Check Availability
              <ArrowRight size={20} />
            </button>
          </form>

          <p className="booking-note">
            <ShieldCheck size={14} />
            Simple booking. Clear communication.
          </p>
        </div>
      </section>

      <section className="benefits-strip" id="about">
        {benefits.map((benefit, index) => {
          const Icon = benefit.icon;

          return (
            <div className="benefit-item" key={benefit.title}>
              <div className={`benefit-icon ${benefit.color}`}>
                <Icon size={27} strokeWidth={1.8} />
              </div>

              <div className="benefit-copy">
                <h3>{benefit.title}</h3>
                <p>{benefit.description}</p>
              </div>

              {index !== benefits.length - 1 && (
                <div className="benefit-divider" />
              )}
            </div>
          );
        })}
      </section>

      <section className="services-preview" id="services">
        <div className="services-intro">
          <span>WHAT WE DO</span>
          <h2>Our Services</h2>
          <p>Thoughtful vehicle care, from routine maintenance to essential repairs.</p>
        </div>

        <div className="service-preview-list">
          {services.map((service) => {
            const Icon = service.icon;

            return (
              <article className="service-preview-item" key={service.name}>
                <Icon size={22} />
                <div>
                  <h3>{service.name}</h3>
                  <p>{service.description}</p>
                </div>
                <ArrowRight size={17} />
              </article>
            );
          })}
        </div>
      </section>

      <section className="connection-indicator">
        <span className={`connection-dot ${backend.connected ? 'online' : ''}`} />
        {backend.loading
          ? 'Connecting to AutoCare Connect'
          : backend.connected
            ? 'AutoCare Connect services online'
            : 'Connecting to services unavailable'}
      </section>

      {authPanel && (
        <div className="panel-backdrop" onMouseDown={() => setAuthPanel(null)}>
          <aside
            className="auth-panel"
            onMouseDown={(event) => event.stopPropagation()}
          >
            <button
              className="panel-close"
              onClick={() => setAuthPanel(null)}
              aria-label="Close panel"
            >
              <X size={21} />
            </button>

            <div className="panel-brand">
              <div className="panel-brand-icon">
                <CarFront size={27} />
              </div>
              <span>
                AutoCare <strong>Connect</strong>
              </span>
            </div>

            <div className="auth-heading">
              <span>WELCOME TO AUTOCARE CONNECT</span>
              <h2>
                {authPanel === 'login' ? 'Welcome back.' : "Let's get you started."}
              </h2>
              <p>
                {authPanel === 'login'
                  ? 'Sign in to manage your vehicles and service bookings.'
                  : 'Create your account and take control of your vehicle care.'}
              </p>
            </div>

            <form
              className="auth-form"
              onSubmit={(event) => {
                event.preventDefault();
                window.alert('Authentication will be connected when we implement the Django accounts API.');
              }}
            >
              {authPanel === 'register' && (
                <label>
                  Full Name
                  <input type="text" placeholder="Enter your full name" required />
                </label>
              )}

              <label>
                Email Address
                <input type="email" placeholder="you@example.com" required />
              </label>

              {authPanel === 'register' && (
                <label>
                  Phone Number
                  <input type="tel" placeholder="07XX XXX XXX" required />
                </label>
              )}

              <label>
                Password
                <input type="password" placeholder="Enter your password" required />
              </label>

              <button type="submit" className="auth-submit">
                {authPanel === 'login' ? 'Sign In' : 'Create My Account'}
                <ArrowRight size={18} />
              </button>
            </form>

            <div className="auth-switch">
              {authPanel === 'login'
                ? "Don't have an account?"
                : 'Already have an account?'}

              <button
                onClick={() => setAuthPanel(authPanel === 'login' ? 'register' : 'login')}
              >
                {authPanel === 'login' ? 'Create account' : 'Sign in'}
              </button>
            </div>

            <div className="panel-security">
              <ShieldCheck size={17} />
              Your information is handled securely.
            </div>
          </aside>
        </div>
      )}
    </main>
  );
}

export default App;
