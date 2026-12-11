import { useCallback, useEffect, useState } from 'react';
import {
  ArrowDownLeft,
  ArrowRight,
  CalendarDays,
  CarFront,
  Check,
  ChevronRight,
  Clock3,
  LayoutDashboard,
  LogOut,
  Menu,
  Plus,
  Settings,
  ShieldCheck,
  Trash2,
  Wrench,
  X,
  Pencil,
  ClipboardList,
  CircleCheck,
  AlertCircle,
  RefreshCw,
  PanelLeftClose,
  PanelLeftOpen,
  ChevronLeft,
  Smartphone,
  Receipt,
} from 'lucide-react';
import {
  getVehicles,
  createVehicle,
  updateVehicle,
  deleteVehicle,
  getServices,
  getBookings,
  createBooking,
  getCustomerEstimates,
  decideCustomerEstimate,
  getCustomerPayments,
  startMpesaPayment,
  getCustomerPaymentStatus,
  getCustomerServiceTracking,
} from './services/api';
import './Dashboard.css';
import CustomerProfileSettings from './CustomerProfileSettings.jsx';

const navigation = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'vehicles', label: 'My Vehicles', icon: CarFront },
  { id: 'bookings', label: 'My Bookings', icon: CalendarDays },
  { id: 'tracking', label: 'Service Tracking', icon: Clock3 },
  { id: 'estimates', label: 'Estimates', icon: ShieldCheck },
  { id: 'payments', label: 'Payments', icon: ArrowDownLeft },
];

const initialVehicle = {
  make: '',
  model: '',
  year: '',
  registration_number: '',
  color: '',
};

const initialBooking = {
  vehicle: '',
  service: '',
  preferred_date: '',
  preferred_time: '',
  issue_description: '',
};

const bookingStatuses = {
  pending: 'Pending',
  confirmed: 'Confirmed',
  in_progress: 'In Progress',
  completed: 'Completed',
  cancelled: 'Cancelled',
};

function getErrorMessage(error) {
  const data = error.response?.data;

  if (!data) {
    return 'Unable to connect to the server. Please try again.';
  }

  if (typeof data.detail === 'string') {
    return data.detail;
  }

  if (typeof data.message === 'string') {
    return data.message;
  }

  return Object.entries(data)
    .map(([field, value]) => {
      const message = Array.isArray(value)
        ? value.join(' ')
        : typeof value === 'object'
          ? JSON.stringify(value)
          : String(value);

      return `${field.replaceAll('_', ' ')}: ${message}`;
    })
    .join(' ');
}

function formatDate(value) {
  if (!value) return 'Not specified';

  return new Date(`${value}T00:00:00`).toLocaleDateString('en-KE', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  });
}

function formatTime(value) {
  if (!value) return 'Time not specified';

  const [hours, minutes] = value.split(':');
  const date = new Date();
  date.setHours(Number(hours), Number(minutes), 0, 0);

  return date.toLocaleTimeString('en-KE', {
    hour: 'numeric',
    minute: '2-digit',
  });
}

function formatCurrency(value) {
  if (value === null || value === undefined || value === '') {
    return 'Awaiting quotation';
  }

  return `KES ${Number(value).toLocaleString('en-KE', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
}

function getTodayDate() {
  const now = new Date();
  const localDate = new Date(now.getTime() - now.getTimezoneOffset() * 60000);
  return localDate.toISOString().split('T')[0];
}

const dashboardPageIds = new Set([
  ...navigation.map((item) => item.id),
  'profile',
]);

function getDashboardPageFromHash() {
  const match = window.location.hash.match(/^#dashboard\/([^/?#]+)/);
  const requestedPage = match?.[1];

  return dashboardPageIds.has(requestedPage) ? requestedPage : 'overview';
}

function Dashboard({ customer, onLogout, onCustomerUpdated }) {
  const [activePage, setActivePage] = useState(getDashboardPageFromHash);
  const [vehicles, setVehicles] = useState([]);
  const [services, setServices] = useState([]);
  const [bookings, setBookings] = useState([]);
  const [estimates, setEstimates] = useState([]);
  const [payments, setPayments] = useState([]);
  const [trackingRecords, setTrackingRecords] = useState([]);
  const [trackingLoading, setTrackingLoading] = useState(false);
  const [paymentPhone, setPaymentPhone] = useState(customer.phone_number || '');
  const [payingBooking, setPayingBooking] = useState(null);
  const [paymentLoading, setPaymentLoading] = useState(false);
  const [checkingPaymentId, setCheckingPaymentId] = useState(null);
  const [estimateAction, setEstimateAction] = useState(null);
  const [loading, setLoading] = useState(true);
  const [bookingLoading, setBookingLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  useEffect(() => {
    if (!error) return undefined;

    const timeoutId = window.setTimeout(() => setError(''), 6000);
    return () => window.clearTimeout(timeoutId);
  }, [error]);

  useEffect(() => {
    if (!success) return undefined;

    const timeoutId = window.setTimeout(() => setSuccess(''), 5000);
    return () => window.clearTimeout(timeoutId);
  }, [success]);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingVehicle, setEditingVehicle] = useState(null);
  const [vehicleForm, setVehicleForm] = useState(initialVehicle);
  const [bookingForm, setBookingForm] = useState(initialBooking);
  const [mobileSidebar, setMobileSidebar] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [bookingPage, setBookingPage] = useState(1);
  const bookingsPerPage = 6;
  const [selectedBooking, setSelectedBooking] = useState(null);

  const loadVehicles = useCallback(async () => {
    try {
      const data = await getVehicles();
      setVehicles(Array.isArray(data) ? data : []);
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    }
  }, []);

  const loadServices = useCallback(async () => {
    try {
      const data = await getServices();
      setServices(Array.isArray(data) ? data : []);
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    }
  }, []);

  const loadBookings = useCallback(async () => {
    try {
      const data = await getBookings();
      setBookings(Array.isArray(data) ? data : []);
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    }
  }, []);

  const loadEstimates = useCallback(async () => {
    try {
      const data = await getCustomerEstimates();
      setEstimates(Array.isArray(data) ? data : data.results || []);
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    }
  }, []);

  const loadPayments = useCallback(async () => {
    try {
      const data = await getCustomerPayments();
      setPayments(Array.isArray(data) ? data : data.results || []);
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    }
  }, []);

  const loadDashboardData = useCallback(async () => {
    setLoading(true);
    setError('');

    await Promise.all([
      loadVehicles(),
      loadServices(),
      loadBookings(),
      loadEstimates(),
      loadPayments(),
    ]);

    setLoading(false);
  }, [loadVehicles, loadServices, loadBookings, loadEstimates, loadPayments]);

  useEffect(() => {
    // Defer the initial request so the effect itself does not synchronously
    // trigger the loading state update.
    const timeoutId = window.setTimeout(() => {
      void loadDashboardData();
    }, 0);

    return () => window.clearTimeout(timeoutId);
  }, [loadDashboardData]);

  useEffect(() => {
    const syncDashboardPage = () => {
      setActivePage(getDashboardPageFromHash());
    };

    window.addEventListener('popstate', syncDashboardPage);
    window.addEventListener('hashchange', syncDashboardPage);

    return () => {
      window.removeEventListener('popstate', syncDashboardPage);
      window.removeEventListener('hashchange', syncDashboardPage);
    };
  }, []);

  const loadTrackingRecords = useCallback(async () => {
    setTrackingLoading(true);
    setError('');
    try {
      const data = await getCustomerServiceTracking();
      setTrackingRecords(Array.isArray(data) ? data : data.results || []);
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    } finally {
      setTrackingLoading(false);
    }
  }, []);

  useEffect(() => {
    if (activePage !== 'tracking') return undefined;

    // Defer the request's loading-state update outside the effect call stack.
    const timeoutId = window.setTimeout(() => {
      void loadTrackingRecords();
    }, 0);

    return () => window.clearTimeout(timeoutId);
  }, [activePage, loadTrackingRecords]);


  const openAddVehicle = () => {
    setEditingVehicle(null);
    setVehicleForm(initialVehicle);
    setError('');
    setSuccess('');
    setModalOpen(true);
  };

  const openEditVehicle = (vehicle) => {
    setEditingVehicle(vehicle);
    setVehicleForm({
      make: vehicle.make,
      model: vehicle.model,
      year: String(vehicle.year),
      registration_number: vehicle.registration_number,
      color: vehicle.color || '',
    });
    setError('');
    setSuccess('');
    setModalOpen(true);
  };

  const updateForm = (event) => {
    const { name, value } = event.target;

    setVehicleForm((current) => ({
      ...current,
      [name]: value,
    }));
  };

  const handleVehicleSubmit = async (event) => {
    event.preventDefault();
    setSaving(true);
    setError('');
    setSuccess('');

    const payload = {
      ...vehicleForm,
      make: vehicleForm.make.trim(),
      model: vehicleForm.model.trim(),
      year: Number(vehicleForm.year),
      registration_number: vehicleForm.registration_number.trim().toUpperCase(),
      color: vehicleForm.color.trim(),
    };

    try {
      if (editingVehicle) {
        await updateVehicle(editingVehicle.id, payload);
        setSuccess('Vehicle details updated successfully.');
      } else {
        await createVehicle(payload);
        setSuccess('Your vehicle has been added successfully.');
      }

      setModalOpen(false);
      setVehicleForm(initialVehicle);
      setEditingVehicle(null);
      await loadVehicles();
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteVehicle = async (vehicle) => {
    const confirmed = window.confirm(
      `Are you sure you want to remove ${vehicle.make} ${vehicle.model} (${vehicle.registration_number})?`
    );

    if (!confirmed) return;

    setError('');
    setSuccess('');

    try {
      await deleteVehicle(vehicle.id);
      setVehicles((current) =>
        current.filter((item) => item.id !== vehicle.id)
      );
      setSuccess('Vehicle removed successfully.');
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    }
  };

  const openBookingForm = () => {
    setBookingForm(initialBooking);
    setError('');
    setSuccess('');
    selectPage('bookings');
    setSelectedBooking(null);
  };

  const updateBookingForm = (event) => {
    const { name, value } = event.target;

    setBookingForm((current) => ({
      ...current,
      [name]: value,
    }));
  };

  const handleBookingSubmit = async (event) => {
    event.preventDefault();
    setError('');
    setSuccess('');

    if (!vehicles.length) {
      setError('Please register a vehicle before booking a service.');
      return;
    }

    if (!services.length) {
      setError('There are currently no services available for booking.');
      return;
    }

    setBookingLoading(true);

    const payload = {
      vehicle: Number(bookingForm.vehicle),
      service: Number(bookingForm.service),
      preferred_date: bookingForm.preferred_date,
      preferred_time: bookingForm.preferred_time,
      issue_description: bookingForm.issue_description.trim(),
    };

    try {
      const createdBooking = await createBooking(payload);
      setBookingForm(initialBooking);
      await loadBookings();
      setSuccess(`Your booking #${createdBooking.id} has been submitted successfully.`);
      setSelectedBooking(createdBooking);
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    } finally {
      setBookingLoading(false);
    }
  };

  const selectPage = (page) => {
    if (!dashboardPageIds.has(page)) return;

    const nextHash = `#dashboard/${page}`;

    if (window.location.hash !== nextHash) {
      window.history.pushState({ dashboardPage: page }, '', nextHash);
    }

    setActivePage(page);
    setMobileSidebar(false);
    setError('');
    setSuccess('');
    setSelectedBooking(null);
  };

  const handleMpesaPayment = async (bookingId) => {
    if (!paymentPhone.trim()) {
      setError('Enter the M-Pesa phone number that should receive the payment prompt.');
      return;
    }

    setPayingBooking(bookingId);
    setError('');
    setSuccess('');

    try {
      const response = await startMpesaPayment(bookingId, paymentPhone.trim());
      await loadPayments();
      setSuccess(response.message || `M-Pesa payment prompt requested for booking #${bookingId}. Check your phone and enter your M-Pesa PIN to approve it.`);
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    } finally {
      setPayingBooking(null);
    }
  };

  const handlePaymentStatusCheck = async (paymentId) => {
    setCheckingPaymentId(paymentId);
    setError('');
    setSuccess('');

    try {
      const response = await getCustomerPaymentStatus(paymentId);

      if (response.payment) {
        setPayments((current) =>
          current.map((payment) =>
            payment.id === paymentId ? { ...payment, ...response.payment } : payment
          )
        );
      } else {
        await loadPayments();
      }

      setSuccess(response.detail || response.message || 'Payment status checked.');
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    } finally {
      setCheckingPaymentId(null);
    }
  };

  const firstName = customer.full_name?.trim().split(' ')[0] || 'Customer';

  const currentPage = navigation.find(
    (item) => item.id === activePage
  );

  const pendingBookings = bookings.filter(
    (booking) => booking.status === 'pending'
  ).length;

  const activeBookings = bookings.filter(
    (booking) => booking.status === 'in_progress'
  ).length;

  const selectedService = services.find(
    (service) => String(service.id) === String(bookingForm.service)
  );

  const sortedBookings = [...bookings].sort(
    (a, b) => new Date(b.created_at) - new Date(a.created_at)
  );
  const totalBookingPages = Math.max(1, Math.ceil(sortedBookings.length / bookingsPerPage));
  // Clamp the displayed page when refreshed data reduces the page count.
  const currentBookingPage = Math.min(bookingPage, totalBookingPages);
  const paginatedBookings = sortedBookings.slice(
    (currentBookingPage - 1) * bookingsPerPage,
    currentBookingPage * bookingsPerPage
  );

  return (
    <div className={`dashboard-shell ${sidebarCollapsed ? "dashboard-sidebar-collapsed" : ""}`}>
      {(error || success) && (
        <div className="dashboard-toast-region" aria-label="Notifications">
          {error && (
            <div className="dashboard-toast error" role="alert">
              <AlertCircle size={19} aria-hidden="true" />
              <span>{error}</span>
              <button type="button" onClick={() => setError('')} aria-label="Dismiss error notification">
                <X size={17} />
              </button>
            </div>
          )}
          {success && (
            <div className="dashboard-toast success" role="status" aria-live="polite">
              <Check size={19} aria-hidden="true" />
              <span>{success}</span>
              <button type="button" onClick={() => setSuccess('')} aria-label="Dismiss success notification">
                <X size={17} />
              </button>
            </div>
          )}
        </div>
      )}
      {mobileSidebar && (
        <button
          className="dashboard-sidebar-backdrop"
          onClick={() => setMobileSidebar(false)}
          aria-label="Close navigation"
        />
      )}

      <aside className={`dashboard-sidebar ${mobileSidebar ? 'sidebar-open' : ''}`}>
        <a href="#dashboard" className="dashboard-brand">
          <span className="dashboard-brand-icon">
            <CarFront size={27} />
          </span>
          <span>
            AutoCare <strong>Connect</strong>
            <small>CUSTOMER PORTAL</small>
          </span>
        </a>

        <div className="sidebar-section-label">WORKSPACE</div>

        <nav className="dashboard-navigation">
          {navigation.map((item) => {
            const Icon = item.icon;

            return (
              <button
                key={item.id}
                className={`dashboard-nav-item ${activePage === item.id ? 'selected' : ''}`}
                onClick={() => selectPage(item.id)}
              >
                <Icon size={19} />
                <span>{item.label}</span>
                {activePage === item.id && <ChevronRight size={16} />}
              </button>
            );
          })}
        </nav>

        <div className="sidebar-bottom">
          <button
            className={`dashboard-nav-item ${activePage === 'profile' ? 'selected' : ''}`}
            onClick={() => selectPage('profile')}
          >
            <Settings size={19} />
            <span>Profile & Settings</span>
          </button>

          <div className="sidebar-help">
            <ShieldCheck size={21} />
            <strong>Your vehicle, our care.</strong>
            <span>Manage your vehicle services in one place.</span>
          </div>

          <button className="dashboard-logout" onClick={onLogout}>
            <LogOut size={18} />
            Sign out
          </button>
        </div>
      </aside>

      <main className="dashboard-main">
        <header className="dashboard-topbar">
          <button
            className="dashboard-mobile-toggle"
            onClick={() => setMobileSidebar(true)}
            aria-label="Open navigation"
          >
            <Menu size={22} />
          </button>

          <button
            className="dashboard-desktop-toggle"
            onClick={() => setSidebarCollapsed((current) => !current)}
            aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
            title={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {sidebarCollapsed ? <PanelLeftOpen size={19} /> : <PanelLeftClose size={19} />}
          </button>

          <div className="dashboard-breadcrumb">
            Customer Portal <ChevronRight size={15} /> {currentPage?.label || 'Overview'}
          </div>

          <div className="dashboard-topbar-right">
            <button
              className="dashboard-notification"
              aria-label="Refresh dashboard"
              onClick={loadDashboardData}
            >
              <RefreshCw size={17} />
            </button>
            <div className="dashboard-user">
              <div className="dashboard-avatar">
                {customer.profile_photo ? (
                  <img
                    src={customer.profile_photo}
                    alt={`${customer.full_name || 'Customer'} profile`}
                  />
                ) : (
                  firstName.charAt(0).toUpperCase()
                )}
              </div>
              <div>
                <strong>{customer.full_name}</strong>
                <span>Customer</span>
              </div>
            </div>
          </div>
        </header>

        <div className="dashboard-content">
          {activePage === 'overview' && (
            <>
              <div className="dashboard-welcome">
                <div>
                  <span className="dashboard-eyebrow">YOUR AUTOCARE SPACE</span>
                  <h1>Welcome back, {firstName}.</h1>
                  <p>Here's an overview of your vehicle care activity.</p>
                </div>
                <button className="dashboard-primary-button" onClick={openBookingForm}>
                  <CalendarDays size={18} />
                  Book a Service
                </button>
              </div>

              <div className="dashboard-stat-grid">
                <article className="dashboard-stat-card">
                  <span className="stat-icon orange"><CarFront size={22} /></span>
                  <span className="stat-label">My Vehicles</span>
                  <strong>{vehicles.length}</strong>
                  <small>Registered vehicles</small>
                </article>

                <article className="dashboard-stat-card">
                  <span className="stat-icon navy"><CalendarDays size={22} /></span>
                  <span className="stat-label">My Bookings</span>
                  <strong>{bookings.length}</strong>
                  <small>Service requests</small>
                </article>

                <article className="dashboard-stat-card">
                  <span className="stat-icon green"><Wrench size={22} /></span>
                  <span className="stat-label">Active Services</span>
                  <strong>{activeBookings}</strong>
                  <small>Currently in progress</small>
                </article>

                <article className="dashboard-stat-card">
                  <span className="stat-icon purple"><ShieldCheck size={22} /></span>
                  <span className="stat-label">Pending Bookings</span>
                  <strong>{pendingBookings}</strong>
                  <small>Awaiting workshop review</small>
                </article>
              </div>

              <section className="dashboard-panel">
                <div className="dashboard-panel-heading">
                  <div>
                    <h2>Your Vehicles</h2>
                    <p>Vehicles registered under your account.</p>
                  </div>
                  <button className="dashboard-text-button" onClick={() => selectPage('vehicles')}>
                    View all <ArrowRight size={16} />
                  </button>
                </div>

                {loading ? (
                  <div className="dashboard-empty">Loading your vehicles...</div>
                ) : vehicles.length === 0 ? (
                  <div className="dashboard-empty">
                    <CarFront size={34} />
                    <strong>No vehicles registered yet</strong>
                    <span>Add your first vehicle to get started with service bookings.</span>
                    <button className="dashboard-primary-button" onClick={openAddVehicle}>
                      <Plus size={17} /> Add your first vehicle
                    </button>
                  </div>
                ) : (
                  <div className="dashboard-vehicle-list">
                    {vehicles.slice(0, 3).map((vehicle) => (
                      <article className="dashboard-vehicle-row" key={vehicle.id}>
                        <span className="vehicle-row-icon"><CarFront size={24} /></span>
                        <div className="vehicle-row-details">
                          <strong>{vehicle.make} {vehicle.model}</strong>
                          <span>{vehicle.registration_number} · {vehicle.year}</span>
                        </div>
                        <span className="vehicle-row-color">{vehicle.color || 'Color not specified'}</span>
                        <button
                          className="vehicle-row-action"
                          onClick={() => openEditVehicle(vehicle)}
                          aria-label={`Edit ${vehicle.registration_number}`}
                        >
                          <Pencil size={17} />
                        </button>
                      </article>
                    ))}
                  </div>
                )}
              </section>

              <section className="dashboard-panel">
                <div className="dashboard-panel-heading">
                  <div>
                    <h2>Recent Bookings</h2>
                    <p>Your latest service requests.</p>
                  </div>
                  <button className="dashboard-text-button" onClick={() => selectPage('bookings')}>
                    View bookings <ArrowRight size={16} />
                  </button>
                </div>

                {loading ? (
                  <div className="dashboard-empty">Loading your bookings...</div>
                ) : bookings.length === 0 ? (
                  <div className="dashboard-empty">
                    <CalendarDays size={34} />
                    <strong>No bookings yet</strong>
                    <span>Your service requests will appear here after you make a booking.</span>
                    <button className="dashboard-primary-button" onClick={openBookingForm}>
                      <Plus size={17} /> Book your first service
                    </button>
                  </div>
                ) : (
                  <div className="dashboard-booking-list">
                    {sortedBookings.slice(0, 3).map((booking) => (
                      <BookingRow key={booking.id} booking={booking} />
                    ))}
                  </div>
                )}
              </section>

            </>
          )}

          {activePage === 'vehicles' && (
            <>
              <div className="dashboard-welcome">
                <div>
                  <span className="dashboard-eyebrow">VEHICLE MANAGEMENT</span>
                  <h1>My Vehicles</h1>
                  <p>Keep your vehicle information up to date.</p>
                </div>
                <button className="dashboard-primary-button" onClick={openAddVehicle}>
                  <Plus size={18} /> Add Vehicle
                </button>
              </div>

              {loading ? (
                <div className="dashboard-panel dashboard-empty">Loading your vehicles...</div>
              ) : vehicles.length === 0 ? (
                <section className="dashboard-panel dashboard-empty">
                  <CarFront size={42} />
                  <strong>Your garage is empty</strong>
                  <span>Add a vehicle to start managing your service history and bookings.</span>
                  <button className="dashboard-primary-button" onClick={openAddVehicle}>
                    <Plus size={17} /> Add your first vehicle
                  </button>
                </section>
              ) : (
                <div className="dashboard-vehicle-grid">
                  {vehicles.map((vehicle) => (
                    <article className="dashboard-vehicle-card" key={vehicle.id}>
                      <div className="vehicle-card-top">
                        <span className="vehicle-card-icon"><CarFront size={29} /></span>
                        <span className="vehicle-card-year">{vehicle.year}</span>
                      </div>
                      <h2>{vehicle.make} {vehicle.model}</h2>
                      <span className="vehicle-card-registration">{vehicle.registration_number}</span>
                      <div className="vehicle-card-meta">
                        <span>Color</span>
                        <strong>{vehicle.color || 'Not specified'}</strong>
                      </div>
                      <div className="vehicle-card-actions">
                        <button onClick={() => openEditVehicle(vehicle)}>
                          <Pencil size={16} /> Edit
                        </button>
                        <button
                          className="delete-vehicle-button"
                          onClick={() => handleDeleteVehicle(vehicle)}
                        >
                          <Trash2 size={16} /> Remove
                        </button>
                      </div>
                    </article>
                  ))}
                </div>
              )}
            </>
          )}

          {activePage === 'bookings' && (
            <>
              <div className="dashboard-welcome">
                <div>
                  <span className="dashboard-eyebrow">SERVICE APPOINTMENTS</span>
                  <h1>My Bookings</h1>
                  <p>Request a service and keep track of your appointments.</p>
                </div>
                <button className="dashboard-primary-button" onClick={openBookingForm}>
                  <Plus size={18} /> Book a Service
                </button>
              </div>

              <section className="dashboard-panel booking-form-panel">
                <div className="dashboard-panel-heading">
                  <div>
                    <h2>Request a service</h2>
                    <p>Choose your vehicle and the service you need.</p>
                  </div>
                  <CalendarDays size={24} className="booking-heading-icon" />
                </div>

                {!vehicles.length ? (
                  <div className="dashboard-empty">
                    <CarFront size={36} />
                    <strong>You need to register a vehicle first</strong>
                    <span>Add a vehicle to your garage before requesting a service.</span>
                    <button className="dashboard-primary-button" onClick={() => selectPage('vehicles')}>
                      <Plus size={17} /> Go to My Vehicles
                    </button>
                  </div>
                ) : !services.length ? (
                  <div className="dashboard-empty">
                    <Wrench size={36} />
                    <strong>No services are currently available</strong>
                    <span>Please check again later.</span>
                  </div>
                ) : (
                  <form className="booking-form" onSubmit={handleBookingSubmit}>
                    <div className="booking-form-grid">
                      <label>
                        Select your vehicle
                        <select
                          name="vehicle"
                          value={bookingForm.vehicle}
                          onChange={updateBookingForm}
                          required
                        >
                          <option value="">Choose a registered vehicle</option>
                          {vehicles.map((vehicle) => (
                            <option key={vehicle.id} value={vehicle.id}>
                              {vehicle.make} {vehicle.model} · {vehicle.registration_number}
                            </option>
                          ))}
                        </select>
                      </label>

                      <label>
                        Select a service
                        <select
                          name="service"
                          value={bookingForm.service}
                          onChange={updateBookingForm}
                          required
                        >
                          <option value="">Choose a service</option>
                          {services.map((service) => (
                            <option key={service.id} value={service.id}>
                              {service.name}
                            </option>
                          ))}
                        </select>
                      </label>

                      <label>
                        Preferred date
                        <input
                          type="date"
                          name="preferred_date"
                          min={getTodayDate()}
                          value={bookingForm.preferred_date}
                          onChange={updateBookingForm}
                          required
                        />
                      </label>

                      <label>
                        Preferred time
                        <input
                          type="time"
                          name="preferred_time"
                          value={bookingForm.preferred_time}
                          onChange={updateBookingForm}
                          required
                        />
                      </label>

                      <label className="booking-form-full">
                        Describe the issue or service needed
                        <textarea
                          name="issue_description"
                          value={bookingForm.issue_description}
                          onChange={updateBookingForm}
                          placeholder="Tell us about the issue you are experiencing or any specific service you need..."
                          rows={4}
                          required
                          maxLength={2000}
                        />
                        <span className="booking-character-count">
                          {bookingForm.issue_description.length}/2000 characters
                        </span>
                      </label>
                    </div>

                    {selectedService && (
                      <div className="booking-service-summary">
                        <div>
                          <span className="dashboard-eyebrow">SELECTED SERVICE</span>
                          <strong>{selectedService.name}</strong>
                          <p>{selectedService.description}</p>
                        </div>
                        <div className="booking-service-price">
                          <strong>{formatCurrency(selectedService.base_price)}</strong>
                          <span><Clock3 size={14} /> About {selectedService.estimated_duration_hours} hour(s)</span>
                        </div>
                      </div>
                    )}

                    <div className="booking-form-footer">
                      <p>Your request will be submitted as pending until the workshop reviews it.</p>
                      <button
                        type="submit"
                        className="dashboard-primary-button"
                        disabled={bookingLoading}
                      >
                        {bookingLoading ? 'Submitting request...' : 'Submit Booking'}
                        {!bookingLoading && <ArrowRight size={17} />}
                      </button>
                    </div>
                  </form>
                )}
              </section>

              {selectedBooking && (
                <section className="dashboard-panel booking-confirmation">
                  <div className="booking-confirmation-icon">
                    <CircleCheck size={30} />
                  </div>
                  <div>
                    <span className="dashboard-eyebrow">BOOKING REQUEST SUBMITTED</span>
                    <h2>Booking #{selectedBooking.id} received</h2>
                    <p>
                      Your request for {selectedBooking.service_name} has been recorded.
                      The workshop will review your appointment request.
                    </p>
                  </div>
                  <button
                    className="dashboard-secondary-button"
                    onClick={() => setSelectedBooking(null)}
                  >
                    Dismiss
                  </button>
                </section>
              )}

              <section className="dashboard-panel">
                <div className="dashboard-panel-heading">
                  <div>
                    <h2>Booking history</h2>
                    <p>All service requests submitted under your account.</p>
                  </div>
                  <button className="dashboard-text-button" onClick={loadBookings}>
                    <RefreshCw size={15} /> Refresh
                  </button>
                </div>

                {loading ? (
                  <div className="dashboard-empty">Loading your bookings...</div>
                ) : bookings.length === 0 ? (
                  <div className="dashboard-empty">
                    <ClipboardList size={38} />
                    <strong>No booking history yet</strong>
                    <span>Your submitted service requests will appear here.</span>
                  </div>
                ) : (
                  <div className="dashboard-booking-list">
                    {paginatedBookings.map((booking) => (
                      <BookingRow key={booking.id} booking={booking} />
                    ))}
                  </div>
                )}

                {!loading && sortedBookings.length > bookingsPerPage && (
                  <div className="dashboard-pagination">
                    <span>Showing {(currentBookingPage - 1) * bookingsPerPage + 1}–{Math.min(currentBookingPage * bookingsPerPage, sortedBookings.length)} of {sortedBookings.length}</span>
                    <div>
                      <button onClick={() => setBookingPage((page) => Math.max(1, Math.min(page, totalBookingPages) - 1))} disabled={currentBookingPage === 1} aria-label="Previous bookings"><ChevronLeft size={17} /></button>
                      <strong>Page {currentBookingPage} of {totalBookingPages}</strong>
                      <button onClick={() => setBookingPage((page) => Math.min(totalBookingPages, Math.min(page, totalBookingPages) + 1))} disabled={currentBookingPage === totalBookingPages} aria-label="Next bookings"><ChevronRight size={17} /></button>
                    </div>
                  </div>
                )}
              </section>
            </>
          )}

          {activePage === 'tracking' && (
            <>
              <div className="dashboard-welcome">
                <div>
                  <span className="dashboard-eyebrow">LIVE WORKSHOP UPDATES</span>
                  <h1>Service Tracking</h1>
                  <p>Follow each confirmed service as the workshop records its progress.</p>
                </div>
                <button className="dashboard-secondary-button" onClick={loadTrackingRecords} disabled={trackingLoading}>
                  <RefreshCw size={15} className={trackingLoading ? 'dashboard-spinning' : ''} /> Refresh tracking
                </button>
              </div>
              {trackingLoading ? (
                <div className="dashboard-empty-state"><Clock3 size={28} /><strong>Loading service updates</strong><span>Fetching the latest workshop progress.</span></div>
              ) : trackingRecords.length === 0 ? (
                <div className="dashboard-empty-state"><Clock3 size={28} /><strong>No tracking updates yet</strong><span>Once a workshop confirms a booking, its service timeline will appear here.</span><button className="dashboard-secondary-button" onClick={() => selectPage('bookings')}>View my bookings <ArrowRight size={16} /></button></div>
              ) : (
                <div className="customer-tracking-list">
                  {trackingRecords.map((record) => (
                    <article className="customer-tracking-card" key={record.id}>
                      <div className="customer-tracking-heading">
                        <div><span className="dashboard-eyebrow">BOOKING #{record.id}</span><h2>{record.service_name || 'Vehicle service'}</h2><p>{[record.vehicle_make, record.vehicle_model].filter(Boolean).join(' ')} · {record.vehicle_registration || 'Registration unavailable'}</p></div>
                        <span className={`customer-tracking-status ${record.status}`}>{record.status?.replaceAll('_', ' ')}</span>
                      </div>
                      <div className="customer-tracking-current"><span>CURRENT STAGE</span><strong>{record.current_stage_label || 'Awaiting workshop confirmation'}</strong><p>{record.current_note || 'The workshop has not posted an update yet.'}</p></div>
                      {record.estimate && <div className="customer-tracking-estimate"><span>ESTIMATE</span><strong>{formatCurrency(record.estimate.total_amount)}</strong><small>{record.estimate.status === 'accepted' ? 'Approved' : record.estimate.status === 'rejected' ? 'Declined' : 'Awaiting your response'}</small></div>}
                      <div className="customer-tracking-timeline">
                        <h3>Progress history</h3>
                        {record.progress_history?.length ? record.progress_history.map((event) => (
                          <div className="customer-tracking-event" key={event.id}>
                            <span className="customer-tracking-dot" />
                            <div><strong>{event.stage_label}</strong><p>{event.note || 'Stage updated by the workshop.'}</p><small>{new Date(event.created_at).toLocaleString('en-KE')} · {event.updated_by_name}</small></div>
                          </div>
                        )) : <p className="customer-tracking-no-events">No workshop progress events have been recorded yet.</p>}
                      </div>
                    </article>
                  ))}
                </div>
              )}
            </>
          )}

          {activePage === 'estimates' && (
            <>
              <div className="dashboard-welcome">
                <div>
                  <span className="dashboard-eyebrow">SERVICE COSTS</span>
                  <h1>My Estimates</h1>
                  <p>Review workshop quotations and approve the work before it proceeds.</p>
                </div>
                <button className="dashboard-secondary-button" onClick={loadEstimates}>
                  <RefreshCw size={15} /> Refresh estimates
                </button>
              </div>

              {loading ? (
                <section className="dashboard-panel dashboard-empty">Loading your estimates...</section>
              ) : estimates.length === 0 ? (
                <section className="dashboard-panel dashboard-empty">
                  <ShieldCheck size={38} />
                  <strong>No estimates available yet</strong>
                  <span>When the workshop prepares a quotation for one of your bookings, it will appear here.</span>
                  <button className="dashboard-secondary-button" onClick={() => selectPage('bookings')}>
                    View my bookings <ArrowRight size={17} />
                  </button>
                </section>
              ) : (
                <div className="customer-estimate-list">
                  {estimates.map((estimate) => {
                    const expired = estimate.valid_until && estimate.valid_until < getTodayDate();
                    const canRespond = estimate.status === 'pending' && !expired;
                    return (
                      <article className="customer-estimate-card" key={estimate.id}>
                        <div className="customer-estimate-heading">
                          <div>
                            <span className="dashboard-eyebrow">BOOKING #{estimate.booking_id}</span>
                            <h2>{estimate.service_name || 'Vehicle service'}</h2>
                            <p>{[estimate.vehicle_make, estimate.vehicle_model].filter(Boolean).join(' ')} · {estimate.vehicle_registration || 'Vehicle'}</p>
                          </div>
                          <span className={`estimate-status ${estimate.status}`}>{estimate.status}</span>
                        </div>
                        {estimate.description && <p className="customer-estimate-description">{estimate.description}</p>}
                        <div className="customer-estimate-breakdown">
                          <div><span>Labour</span><strong>{formatCurrency(estimate.labour_cost)}</strong></div>
                          <div><span>Parts</span><strong>{formatCurrency(estimate.parts_cost)}</strong></div>
                          <div className="estimate-total"><span>Total estimate</span><strong>{formatCurrency(estimate.total_amount)}</strong></div>
                        </div>
                        <div className="customer-estimate-footer">
                          <span>{estimate.valid_until ? `Valid until ${formatDate(estimate.valid_until)}` : 'No expiry date specified'}{expired ? ' · Expired' : ''}</span>
                          {canRespond ? (
                            <div className="estimate-response-actions">
                              <button className="dashboard-secondary-button" disabled={estimateAction === estimate.id} onClick={async () => {
                                setEstimateAction(estimate.id); setError(''); setSuccess('');
                                try { await decideCustomerEstimate(estimate.id, 'rejected'); await loadEstimates(); setSuccess(`Estimate for booking #${estimate.booking_id} rejected.`); }
                                catch (requestError) { setError(getErrorMessage(requestError)); }
                                finally { setEstimateAction(null); }
                              }}>Reject</button>
                              <button className="dashboard-primary-button" disabled={estimateAction === estimate.id} onClick={async () => {
                                setEstimateAction(estimate.id); setError(''); setSuccess('');
                                try { await decideCustomerEstimate(estimate.id, 'accepted'); await loadEstimates(); setSuccess(`Estimate for booking #${estimate.booking_id} accepted.`); }
                                catch (requestError) { setError(getErrorMessage(requestError)); }
                                finally { setEstimateAction(null); }
                              }}>{estimateAction === estimate.id ? 'Submitting...' : 'Accept estimate'}</button>
                            </div>
                          ) : (
                            <span className="estimate-response-note">{expired ? 'This estimate has expired.' : `You ${estimate.status} this estimate.`}</span>
                          )}
                        </div>
                      </article>
                    );
                  })}
                </div>
              )}
            </>
          )}

          {activePage === 'payments' && (
            <>
              <div className="dashboard-welcome">
                <div>
                  <span className="dashboard-eyebrow">SECURE SERVICE PAYMENTS</span>
                  <h1>Payments</h1>
                  <p>Pay accepted workshop estimates and review your M-Pesa transaction history.</p>
                </div>
                <button className="dashboard-secondary-button" onClick={async () => {
                  setPaymentLoading(true);
                  await Promise.all([loadPayments(), loadEstimates()]);
                  setPaymentLoading(false);
                }} disabled={paymentLoading}>
                  <RefreshCw size={15} /> {paymentLoading ? 'Refreshing...' : 'Refresh payments'}
                </button>
              </div>

              <section className="dashboard-panel customer-payment-method-panel">
                <div className="dashboard-panel-heading">
                  <div>
                    <h2><Smartphone size={20} /> M-Pesa payment details</h2>
                    <p>Enter the Kenyan phone number that should receive the STK Push prompt.</p>
                  </div>
                  <span className="customer-payment-method-mark">M-PESA</span>
                </div>
                <label className="customer-payment-phone-field">
                  M-Pesa phone number
                  <input
                    type="tel"
                    inputMode="tel"
                    value={paymentPhone}
                    onChange={(event) => setPaymentPhone(event.target.value)}
                    placeholder="0712 345 678 or 254712345678"
                    autoComplete="tel"
                  />
                </label>
                <p className="customer-payment-hint">You will receive a payment request on your phone. Confirm the amount and business details before entering your M-Pesa PIN.</p>
              </section>

              <section className="dashboard-panel customer-payment-estimates">
                <div className="dashboard-panel-heading">
                  <div>
                    <h2>Estimates ready for payment</h2>
                    <p>Only accepted, unexpired estimates can be paid.</p>
                  </div>
                  <span className="customer-payment-count">{estimates.filter((estimate) => estimate.status === 'accepted' && (!estimate.valid_until || estimate.valid_until >= getTodayDate())).length} available</span>
                </div>
                {loading ? (
                  <div className="dashboard-empty">Loading accepted estimates...</div>
                ) : estimates.filter((estimate) => estimate.status === 'accepted' && (!estimate.valid_until || estimate.valid_until >= getTodayDate())).length === 0 ? (
                  <div className="dashboard-empty">
                    <ShieldCheck size={36} />
                    <strong>No estimates ready for payment</strong>
                    <span>Once you accept a valid workshop estimate, it will appear here.</span>
                    <button className="dashboard-secondary-button" onClick={() => selectPage('estimates')}>Review estimates <ArrowRight size={16} /></button>
                  </div>
                ) : (
                  <div className="customer-payment-estimate-list">
                    {estimates.filter((estimate) => estimate.status === 'accepted' && (!estimate.valid_until || estimate.valid_until >= getTodayDate())).map((estimate) => {
                      const relatedPayments = payments.filter((payment) => Number(payment.booking_id ?? payment.booking) === Number(estimate.booking_id));
                      const paid = relatedPayments.some((payment) => payment.status === 'paid');
                      const pending = relatedPayments.some((payment) => payment.status === 'pending');
                      return (
                        <article className="customer-payment-estimate-card" key={estimate.id}>
                          <div className="customer-payment-estimate-info">
                            <span className="dashboard-eyebrow">BOOKING #{estimate.booking_id}</span>
                            <h3>{estimate.service_name || 'Vehicle service'}</h3>
                            <p>{[estimate.vehicle_make, estimate.vehicle_model].filter(Boolean).join(' ')} · {estimate.vehicle_registration || 'Vehicle'}</p>
                          </div>
                          <div className="customer-payment-estimate-total">
                            <span>Accepted estimate</span>
                            <strong>{formatCurrency(estimate.total_amount)}</strong>
                          </div>
                          <div className="customer-payment-estimate-action">
                            {paid ? (
                              <span className="customer-payment-state paid"><Check size={15} /> Paid</span>
                            ) : pending ? (
                              <span className="customer-payment-state pending"><Clock3 size={15} /> Payment pending</span>
                            ) : (
                              <button className="dashboard-primary-button" onClick={() => handleMpesaPayment(estimate.booking_id)} disabled={payingBooking === estimate.booking_id}>
                                <Smartphone size={16} /> {payingBooking === estimate.booking_id ? 'Sending prompt...' : 'Pay with M-Pesa'}
                              </button>
                            )}
                          </div>
                        </article>
                      );
                    })}
                  </div>
                )}
              </section>

              <section className="dashboard-panel customer-payment-history">
                <div className="dashboard-panel-heading">
                  <div>
                    <h2><Receipt size={20} /> Transaction history</h2>
                    <p>Payment records and M-Pesa receipts associated with your bookings.</p>
                  </div>
                  <span className="customer-payment-count">{payments.length} records</span>
                </div>
                {paymentLoading && payments.length === 0 ? (
                  <div className="dashboard-empty">Loading payment history...</div>
                ) : payments.length === 0 ? (
                  <div className="dashboard-empty">
                    <Receipt size={36} />
                    <strong>No transactions yet</strong>
                    <span>Your payment attempts and completed transactions will appear here.</span>
                  </div>
                ) : (
                  <div className="customer-payment-history-list">
                    {payments.map((payment) => (
                      <article className="customer-payment-history-row" key={payment.id}>
                        <span className={`customer-payment-history-icon ${payment.status}`}><Smartphone size={20} /></span>
                        <div className="customer-payment-history-main">
                          <strong>Booking #{payment.booking_id ?? payment.booking} · {payment.service_name || 'Vehicle service'}</strong>
                          <span>{payment.vehicle_registration || 'Vehicle'} · {payment.phone_number || 'Phone not recorded'}</span>
                          <small>{payment.created_at ? new Date(payment.created_at).toLocaleString('en-KE') : 'Date not available'}{payment.mpesa_receipt_number ? ` · Receipt ${payment.mpesa_receipt_number}` : ''}</small>
                        </div>
                        <div className="customer-payment-history-meta">
                          <strong>{formatCurrency(payment.amount)}</strong>
                          <span className={`customer-payment-state ${payment.status}`}>{payment.status}</span>
                          {payment.status === 'pending' && (
                            <button
                              className="customer-payment-check-button"
                              onClick={() => handlePaymentStatusCheck(payment.id)}
                              disabled={checkingPaymentId === payment.id}
                            >
                              <RefreshCw
                                size={14}
                                className={checkingPaymentId === payment.id ? 'customer-payment-check-spinning' : ''}
                              />
                              {checkingPaymentId === payment.id ? 'Checking...' : 'Check status'}
                            </button>
                          )}
                        </div>
                      </article>
                    ))}
                  </div>
                )}
              </section>
            </>
          )}

          {activePage === 'profile' && (
            <CustomerProfileSettings
               customer={customer}
               onCustomerUpdated={onCustomerUpdated}
            />
          )}
        </div>
      </main>

      {modalOpen && (
        <div className="vehicle-modal-backdrop" onMouseDown={() => setModalOpen(false)}>
          <section className="vehicle-modal" onMouseDown={(event) => event.stopPropagation()}>
            <div className="vehicle-modal-heading">
              <div>
                <span className="dashboard-eyebrow">YOUR GARAGE</span>
                <h2>{editingVehicle ? 'Update vehicle' : 'Add a vehicle'}</h2>
                <p>Enter the details of your vehicle below.</p>
              </div>
              <button onClick={() => setModalOpen(false)} aria-label="Close form">
                <X size={21} />
              </button>
            </div>

            <form className="vehicle-form" onSubmit={handleVehicleSubmit}>
              <div className="vehicle-form-grid">
                <label>
                  Make
                  <input name="make" value={vehicleForm.make} onChange={updateForm} placeholder="e.g. Toyota" required />
                </label>
                <label>
                  Model
                  <input name="model" value={vehicleForm.model} onChange={updateForm} placeholder="e.g. Axio" required />
                </label>
                <label>
                  Manufacturing year
                  <input name="year" type="number" min="1900" max={new Date().getFullYear() + 1} value={vehicleForm.year} onChange={updateForm} placeholder="e.g. 2018" required />
                </label>
                <label>
                  Registration number
                  <input name="registration_number" value={vehicleForm.registration_number} onChange={updateForm} placeholder="e.g. KCA 123A" required />
                </label>
                <label className="vehicle-form-full">
                  Color
                  <input name="color" value={vehicleForm.color} onChange={updateForm} placeholder="e.g. Silver" />
                </label>
              </div>

              <div className="vehicle-form-actions">
                <button type="button" className="dashboard-secondary-button" onClick={() => setModalOpen(false)}>
                  Cancel
                </button>
                <button type="submit" className="dashboard-primary-button" disabled={saving}>
                  {saving ? 'Saving...' : editingVehicle ? 'Save Changes' : 'Add Vehicle'}
                  {!saving && <ArrowRight size={17} />}
                </button>
              </div>
            </form>
          </section>
        </div>
      )}
    </div>
  );
}

function BookingRow({ booking }) {
  const status = bookingStatuses[booking.status] || booking.status;

  return (
    <article className="dashboard-booking-row">
      <div className="booking-row-icon">
        <CalendarDays size={22} />
      </div>
      <div className="booking-row-main">
        <div className="booking-row-title">
          <strong>Booking #{booking.id} · {booking.service_name}</strong>
          <span className={`booking-status status-${booking.status}`}>
            {status}
          </span>
        </div>
        <span>
          {booking.vehicle_make} {booking.vehicle_model} · {booking.vehicle_registration}
        </span>
        <small>
          {formatDate(booking.preferred_date)} at {formatTime(booking.preferred_time)}
        </small>
      </div>
      <div className="booking-row-amount">
        <strong>{formatCurrency(booking.quoted_amount ?? booking.service_base_price)}</strong>
        <small>{booking.quoted_amount ? 'Workshop quotation' : 'Catalogue base price'}</small>
      </div>
    </article>
  );
}

export default Dashboard;
