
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
  CheckCircle2,
  Settings2,
} from 'lucide-react';
import {
  checkBackendConnection,
  registerCustomer,
  loginCustomer,
  loginWorkshopStaff,
  getWorkshopBookings,
  getCurrentCustomer,
  logoutCustomer,
  getServices,
  createContactEnquiry,
} from './services/api';
import Dashboard from './Dashboard.jsx';
import WorkshopDashboard from './WorkshopDashboard.jsx';
import './App.css';

const serviceIconMap = [Wrench, Gauge, ShieldCheck, Settings2, CarFront];

function getServiceIcon(index) {
  return serviceIconMap[index % serviceIconMap.length];
}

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

function getErrorMessage(error) {
  const data = error.response?.data;

  if (!data) {
    return 'Unable to reach the server. Please check your connection and try again.';
  }

  if (typeof data.detail === 'string') {
    return data.detail;
  }

  if (typeof data.error === 'string') {
    return data.error;
  }

  if (typeof data === 'string') {
    return data;
  }

  const messages = Object.entries(data)
    .map(([field, value]) => {
      const readableField = field.replaceAll('_', ' ');
      const readableValue = Array.isArray(value)
        ? value.join(' ')
        : String(value);

      return `${readableField}: ${readableValue}`;
    })
    .join(' ');

  return messages || 'Something went wrong. Please try again.';
}

function App() {
  const [backend, setBackend] = useState({
    loading: true,
    connected: false,
    message: '',
  });

  const [authPanel, setAuthPanel] = useState(null);
  const [mobileMenu, setMobileMenu] = useState(false);
  const [serviceMenu, setServiceMenu] = useState(false);
  const [customer, setCustomer] = useState(null);
  const [workshopStaff, setWorkshopStaff] = useState(null);
  const [authLoading, setAuthLoading] = useState(false);
  const [authError, setAuthError] = useState('');
  const [authSuccess, setAuthSuccess] = useState('');
  const [services, setServices] = useState([]);
  const [servicesLoading, setServicesLoading] = useState(true);
  const [servicesError, setServicesError] = useState('');
  const [contactForm, setContactForm] = useState({ full_name: '', email: '', phone_number: '', subject: '', message: '' });
  const [contactLoading, setContactLoading] = useState(false);
  const [contactError, setContactError] = useState('');
  const [contactSuccess, setContactSuccess] = useState('');

  const [authData, setAuthData] = useState({
    full_name: '',
    email: '',
    phone_number: '',
    password: '',
    password_confirm: '',
  });

  const [booking, setBooking] = useState({
    service: '',
    date: '',
    registration: '',
  });

  useEffect(() => {
    let active = true;

    getServices()
      .then((data) => {
        if (active) {
          setServices(Array.isArray(data) ? data : data.results || []);
          setServicesError('');
        }
      })
      .catch(() => {
        if (active) {
          setServices([]);
          setServicesError('Service options could not be loaded. Please try again shortly.');
        }
      })
      .finally(() => {
        if (active) setServicesLoading(false);
      });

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

    const token = localStorage.getItem('accessToken');
    const accountType = localStorage.getItem('accountType');

    if (token && accountType === 'workshop') {
      let savedStaff = null;

      try {
        savedStaff = JSON.parse(
          localStorage.getItem('workshopStaff') || 'null'
        );
      } catch {
        savedStaff = null;
      }

      getWorkshopBookings()
        .then(() => {
          if (active && savedStaff) {
            setWorkshopStaff(savedStaff);
          } else if (active) {
            logoutCustomer();
          }
        })
        .catch(() => {
          logoutCustomer();

          if (active) {
            setWorkshopStaff(null);
          }
        });
    } else if (token) {
      getCurrentCustomer()
        .then((data) => {
          if (active) {
            localStorage.setItem('accountType', 'customer');
            setCustomer(data);
          }
        })
        .catch(() => {
          logoutCustomer();

          if (active) {
            setCustomer(null);
          }
        });
    }

    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!authSuccess) return undefined;
    const timeout = window.setTimeout(() => setAuthSuccess(''), 5000);
    return () => window.clearTimeout(timeout);
  }, [authSuccess]);

  const updateContactForm = (event) => {
    const { name, value } = event.target;
    setContactForm((current) => ({ ...current, [name]: value }));
    setContactError('');
    setContactSuccess('');
  };

  const handleContactSubmit = async (event) => {
    event.preventDefault();
    setContactLoading(true);
    setContactError('');
    setContactSuccess('');

    try {
      const response = await createContactEnquiry(contactForm);
      setContactSuccess(response.message || 'Your enquiry has been received. Our team will get back to you.');
      setContactForm({ full_name: '', email: '', phone_number: '', subject: '', message: '' });
    } catch (error) {
      setContactError(getErrorMessage(error));
    } finally {
      setContactLoading(false);
    }
  };

  const updateBooking = (event) => {
    const { name, value } = event.target;

    setBooking((current) => ({
      ...current,
      [name]: value,
    }));
  };

  const updateAuthData = (event) => {
    const { name, value } = event.target;

    setAuthData((current) => ({
      ...current,
      [name]: value,
    }));

    setAuthError('');
    setAuthSuccess('');
  };

  const handleBooking = (event) => {
    event.preventDefault();

    if (
      !booking.service ||
      !booking.date ||
      !booking.registration.trim()
    ) {
      window.alert('Please complete all booking details.');
      return;
    }

    if (!customer) {
      setAuthData({
        full_name: '',
        email: '',
        phone_number: '',
        password: '',
        password_confirm: '',
      });

      setAuthPanel('register');
      return;
    }

    window.alert(
      'Your account is ready. Booking submission will be connected in the booking implementation phase.'
    );
  };

  const openAuth = (type) => {
    setAuthPanel(type);
    setAuthError('');
    setAuthSuccess('');

    setAuthData({
      full_name: '',
      email: '',
      phone_number: '',
      password: '',
      password_confirm: '',
    });

    setMobileMenu(false);
  };

  const handleAuthSubmit = async (event) => {
    event.preventDefault();

    setAuthError('');
    setAuthSuccess('');
    setAuthLoading(true);

    try {
      let response;

      if (authPanel === 'register') {
        if (authData.password !== authData.password_confirm) {
          setAuthError('Your passwords do not match.');
          setAuthLoading(false);
          return;
        }

        response = await registerCustomer({
          full_name: authData.full_name.trim(),
          email: authData.email.trim(),
          phone_number: authData.phone_number.trim(),
          password: authData.password,
          password_confirm: authData.password_confirm,
        });

        localStorage.setItem('accountType', 'customer');
        localStorage.removeItem('workshopStaff');

        setCustomer(response.customer);
        setWorkshopStaff(null);
        setAuthSuccess('Your account has been created successfully.');
      } else if (authPanel === 'workshop-login') {
        logoutCustomer();

        response = await loginWorkshopStaff({
          email: authData.email.trim(),
          password: authData.password,
        });

        localStorage.setItem('accountType', 'workshop');
        localStorage.setItem('workshopStaff', JSON.stringify(response.staff));

        setWorkshopStaff(response.staff);
        setCustomer(null);
        setAuthSuccess('Workshop staff sign-in successful.');
      } else {
        response = await loginCustomer({
          email: authData.email.trim(),
          password: authData.password,
        });

        localStorage.setItem('accountType', 'customer');
        localStorage.removeItem('workshopStaff');

        setCustomer(response.customer);
        setWorkshopStaff(null);
        setAuthSuccess('You have signed in successfully.');
      }

      setAuthData({
        full_name: '',
        email: '',
        phone_number: '',
        password: '',
        password_confirm: '',
      });

      setAuthPanel(null);
    } catch (error) {
      setAuthError(getErrorMessage(error));
    } finally {
      setAuthLoading(false);
    }
  };

  const handleLogout = () => {
    logoutCustomer();
    setCustomer(null);
    setWorkshopStaff(null);
    setAuthPanel(null);
    setAuthSuccess('You have been signed out.');
  };

  if (workshopStaff) {
    return (
      <WorkshopDashboard
        staff={workshopStaff}
        onLogout={handleLogout}
      />
    );
  }

  if (customer) {
    return (
      <Dashboard
        customer={customer}
        onLogout={handleLogout}
        onCustomerUpdated={setCustomer}
      />
    );
  }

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
            <span className="brand-tagline">
              Book · Service · Track · Pay
            </span>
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

        <nav
          className={`main-navigation ${
            mobileMenu ? 'navigation-open' : ''
          }`}
        >
          <a
            className="nav-link active"
            href="#home"
            onClick={() => setMobileMenu(false)}
          >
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
                    href={`#service-${service.id}`}
                    key={service.id}
                    onClick={() => {
                      setServiceMenu(false);
                      setMobileMenu(false);
                    }}
                  >
                    {service.name}
                  </a>
                ))}
                {!servicesLoading && services.length === 0 && (
                  <span className="dropdown-empty">No services available</span>
                )}
              </div>
            )}
          </div>

          <a
            className="nav-link"
            href="#how-it-works"
            onClick={() => setMobileMenu(false)}
          >
            How It Works
          </a>

          <a
            className="nav-link"
            href="#about"
            onClick={() => setMobileMenu(false)}
          >
            About Us
          </a>

          <a
            className="nav-link"
            href="#contact"
            onClick={() => setMobileMenu(false)}
          >
            Contact
          </a>
        </nav>

        <div className="header-actions">
          <button
            className="login-button"
            onClick={() => openAuth('login')}
          >
            <UserRound size={18} />
            Login
          </button>

          <button
            className="register-button"
            onClick={() => openAuth('register')}
          >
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
            <button
              className="primary-cta"
              onClick={() => openAuth('register')}
            >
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

        <div className="booking-card" id="quick-booking">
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
                {services.map((service) => (
                  <option key={service.id} value={service.name}>
                    {service.name}
                  </option>
                ))}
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

      <section className="benefits-strip" id="benefits">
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
          <p>
            Thoughtful vehicle care, from routine maintenance to essential repairs.
          </p>
        </div>

        <div className="service-preview-list">
          {servicesLoading && (
            <p className="service-feedback">Loading available services…</p>
          )}
          {!servicesLoading && servicesError && (
            <p className="service-feedback" role="status">{servicesError}</p>
          )}
          {!servicesLoading && !servicesError && services.length === 0 && (
            <p className="service-feedback">There are no active services available at the moment.</p>
          )}
          {services.map((service, index) => {
            const Icon = getServiceIcon(index);

            return (
              <article
                className="service-preview-item"
                id={`service-${service.id}`}
                key={service.id}
              >
                <Icon size={23} />
                <div>
                  <h3>{service.name}</h3>
                  <p>{service.description}</p>
                </div>
                <button
                  type="button"
                  className="service-card-action"
                  aria-label={`Book ${service.name}`}
                  onClick={() => {
                    setBooking((current) => ({ ...current, service: service.name }));
                    document.getElementById('quick-booking')?.scrollIntoView({ behavior: 'smooth', block: 'center' });
                  }}
                >
                  <ArrowRight size={18} />
                </button>
              </article>
            );
          })}
        </div>
      </section>

      <section className="how-it-works-section" id="how-it-works">
        <div className="section-heading-block">
          <span>THE PROCESS</span>
          <h2>Vehicle care, without the guesswork.</h2>
          <p>One connected process keeps you informed from the first booking to collection.</p>
        </div>
        <div className="process-steps">
          <article className="process-step">
            <span className="process-number">01</span>
            <CalendarDays size={25} />
            <h3>Book your service</h3>
            <p>Choose an available service and submit your vehicle and appointment details.</p>
          </article>
          <article className="process-step">
            <span className="process-number">02</span>
            <Settings2 size={25} />
            <h3>Get an assessment</h3>
            <p>The workshop reviews your vehicle and prepares an estimate for your approval.</p>
          </article>
          <article className="process-step">
            <span className="process-number">03</span>
            <Smartphone size={25} />
            <h3>Approve and pay</h3>
            <p>Review the estimate and use the available M-Pesa payment process.</p>
          </article>
          <article className="process-step">
            <span className="process-number">04</span>
            <CheckCircle2 size={25} />
            <h3>Follow progress</h3>
            <p>Keep track of service updates and know when your vehicle is ready.</p>
          </article>
        </div>
      </section>

      <section className="about-section" id="about">
        <div className="about-mark"><CarFront size={42} /><Wrench size={21} /></div>
        <div className="about-copy">
          <span>ABOUT AUTOCARE CONNECT</span>
          <h2>A clearer connection between drivers and vehicle care.</h2>
          <p>AutoCare Connect brings service booking, workshop estimates, M-Pesa payments and vehicle progress updates into one place. The goal is to make the service journey easier to follow and clearer for both customers and workshop teams.</p>
          <a href="#how-it-works" className="text-link">See how it works <ArrowRight size={16} /></a>
        </div>
      </section>

      <section className="contact-section" id="contact">
        <div className="contact-intro">
          <span>CONTACT OUR TEAM</span>
          <h2>Have a question about your vehicle?</h2>
          <p>Send our team an enquiry and we will get back to you using the contact details you provide.</p>
          <div className="contact-assurance"><ShieldCheck size={18} /> Your enquiry is saved securely for our team to review.</div>
        </div>
        <form className="contact-form" onSubmit={handleContactSubmit}>
          <div className="contact-form-grid">
            <label>Full name<input name="full_name" value={contactForm.full_name} onChange={updateContactForm} placeholder="Your full name" autoComplete="name" maxLength={120} required /></label>
            <label>Email address<input type="email" name="email" value={contactForm.email} onChange={updateContactForm} placeholder="you@example.com" autoComplete="email" maxLength={254} required /></label>
            <label>Phone number <span>Optional</span><input type="tel" name="phone_number" value={contactForm.phone_number} onChange={updateContactForm} placeholder="07XX XXX XXX" autoComplete="tel" maxLength={20} /></label>
            <label>Subject<input name="subject" value={contactForm.subject} onChange={updateContactForm} placeholder="How can we help?" maxLength={160} required /></label>
          </div>
          <label className="contact-message-label">Message<textarea name="message" value={contactForm.message} onChange={updateContactForm} placeholder="Tell us a little about your enquiry..." rows={5} maxLength={3000} required /></label>
          {contactError && <p className="contact-form-feedback error" role="alert">{contactError}</p>}
          {contactSuccess && <p className="contact-form-feedback success" role="status">{contactSuccess}</p>}
          <button className="contact-cta" type="submit" disabled={contactLoading}>{contactLoading ? 'Sending enquiry…' : 'Send enquiry'} <ArrowRight size={18} /></button>
        </form>
      </section>

      <section className="connection-indicator">
        <span
          className={`connection-dot ${
            backend.connected ? 'online' : ''
          }`}
        />
        {backend.loading
          ? 'Connecting to AutoCare Connect'
          : backend.connected
            ? 'AutoCare Connect services online'
            : 'Connecting to services unavailable'}
      </section>

      {authSuccess && (
        <div className="auth-success-message" role="status">
          <CheckCircle2 size={19} />
          <span>{authSuccess}</span>
          <button type="button" onClick={() => setAuthSuccess('')} aria-label="Dismiss notification">
            <X size={17} />
          </button>
        </div>
      )}

      {authPanel && (
        <div
          className="panel-backdrop"
          onMouseDown={() => setAuthPanel(null)}
        >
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
                {authPanel === 'workshop-login'
                  ? 'Workshop staff access.'
                  : authPanel === 'login'
                    ? 'Welcome back.'
                    : "Let's get you started."}
              </h2>
              <p>
                {authPanel === 'workshop-login'
                  ? 'Sign in to manage customer appointments and service progress.'
                  : authPanel === 'login'
                    ? 'Sign in to manage your vehicles and service bookings.'
                    : 'Create your account and take control of your vehicle care.'}
              </p>
            </div>

            <form className="auth-form" onSubmit={handleAuthSubmit}>
              {authPanel === 'register' && (
                <label>
                  Full Name
                  <input
                    type="text"
                    name="full_name"
                    value={authData.full_name}
                    onChange={updateAuthData}
                    placeholder="Enter your full name"
                    autoComplete="name"
                    required
                  />
                </label>
              )}

              <label>
                Email Address
                <input
                  type="email"
                  name="email"
                  value={authData.email}
                  onChange={updateAuthData}
                  placeholder="you@example.com"
                  autoComplete="email"
                  required
                />
              </label>

              {authPanel === 'register' && (
                <label>
                  Phone Number
                  <input
                    type="tel"
                    name="phone_number"
                    value={authData.phone_number}
                    onChange={updateAuthData}
                    placeholder="07XX XXX XXX"
                    autoComplete="tel"
                    required
                  />
                </label>
              )}

              <label>
                Password
                <input
                  type="password"
                  name="password"
                  value={authData.password}
                  onChange={updateAuthData}
                  placeholder="Enter your password"
                  autoComplete={
                    authPanel === 'register'
                      ? 'new-password'
                      : 'current-password'
                  }
                  required
                />
              </label>

              {authPanel === 'register' && (
                <label>
                  Confirm Password
                  <input
                    type="password"
                    name="password_confirm"
                    value={authData.password_confirm}
                    onChange={updateAuthData}
                    placeholder="Confirm your password"
                    autoComplete="new-password"
                    required
                  />
                </label>
              )}

              {authError && (
                <p className="auth-error-message" role="alert">
                  {authError}
                </p>
              )}

              <button
                type="submit"
                className="auth-submit"
                disabled={authLoading}
              >
                {authLoading
                  ? 'Please wait...'
                  : authPanel === 'register'
                    ? 'Create My Account'
                    : authPanel === 'workshop-login'
                      ? 'Access Workshop Portal'
                      : 'Sign In'}

                {!authLoading && <ArrowRight size={18} />}
              </button>
            </form>

            <div className="auth-switch">
              {authPanel === 'register'
                ? 'Already have an account?'
                : "Don't have an account?"}

              <button
                onClick={() => {
                  setAuthPanel(
                    authPanel === 'register' ? 'login' : 'register'
                  );

                  setAuthError('');
                  setAuthSuccess('');

                  setAuthData({
                    full_name: '',
                    email: '',
                    phone_number: '',
                    password: '',
                    password_confirm: '',
                  });
                }}
              >
                {authPanel === 'register' ? 'Sign in' : 'Create account'}
              </button>
            </div>

            {authPanel !== 'workshop-login' && (
              <div className="auth-switch workshop-auth-switch">
                Workshop team member?
                <button
                  onClick={() => openAuth('workshop-login')}
                >
                  Staff sign in
                </button>
              </div>
            )}

            {authPanel === 'workshop-login' && (
              <div className="auth-switch workshop-auth-switch">
                Are you a customer?
                <button
                  onClick={() => openAuth('login')}
                >
                  Customer sign in
                </button>
              </div>
            )}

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
