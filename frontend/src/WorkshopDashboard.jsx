import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Activity,
  CalendarDays,
  CheckCircle2,
  ChevronDown,
  Clock3,
  LogOut,
  RefreshCw,
  Search,
  UserRound,
  Wrench,
  XCircle,
  CarFront,
  Phone,
  Mail,
  ClipboardList,
  AlertCircle,
  PanelLeftClose,
  PanelLeftOpen,
  ChevronLeft,
  ChevronRight,
  CreditCard,
  BadgeCheck,
  Wallet,
  ReceiptText
} from 'lucide-react';
import {
  getWorkshopBookings,
  updateWorkshopBookingStatus,
  createWorkshopEstimate,
  updateWorkshopEstimate,
  getWorkshopPayments,
  getWorkshopServiceProgress,
  updateWorkshopServiceProgress
} from './services/api';
import './WorkshopDashboard.css';

const statusLabels = {
  pending: 'Pending',
  confirmed: 'Confirmed',
  in_progress: 'In progress',
  completed: 'Completed',
  cancelled: 'Cancelled'
};

const allowedTransitions = {
  pending: ['confirmed', 'cancelled'],
  confirmed: ['in_progress', 'cancelled'],
  in_progress: ['completed'],
  completed: [],
  cancelled: []
};

const serviceStages = [
  ['booking_confirmed', 'Booking Confirmed'],
  ['vehicle_received', 'Vehicle Received'],
  ['inspection_in_progress', 'Inspection in Progress'],
  ['estimate_prepared', 'Estimate Prepared'],
  ['awaiting_customer_approval', 'Awaiting Customer Approval'],
  ['repair_in_progress', 'Repair in Progress'],
  ['quality_check', 'Quality Check'],
  ['ready_for_collection', 'Ready for Collection'],
  ['completed', 'Completed']
];

const formatDate = (value) => {
  if (!value) return 'Not specified';

  return new Date(`${value}T00:00:00`).toLocaleDateString('en-KE', {
    day: 'numeric',
    month: 'short',
    year: 'numeric'
  });
};

const formatTime = (value) => {
  if (!value) return 'Not specified';

  const [hours, minutes] = value.split(':');
  const date = new Date();
  date.setHours(Number(hours), Number(minutes), 0, 0);

  return date.toLocaleTimeString('en-KE', {
    hour: 'numeric',
    minute: '2-digit'
  });
};

const formatCurrency = (value) => {
  if (value === null || value === undefined || value === '') {
    return 'Not quoted';
  }

  return `KES ${Number(value).toLocaleString('en-KE')}`;
};

function WorkshopDashboard({ staff, onLogout }) {
  const [bookings, setBookings] = useState([]);
  const [payments, setPayments] = useState([]);
  const [paymentsLoaded, setPaymentsLoaded] = useState(false);
  const [paymentsError, setPaymentsError] = useState('');
  const [progressRecords, setProgressRecords] = useState({});
  const [progressNotes, setProgressNotes] = useState({});
  const [activeSection, setActiveSection] = useState('bookings');
  const [paymentsLoading, setPaymentsLoading] = useState(false);
  const [paymentsRefreshing, setPaymentsRefreshing] = useState(false);
  const [paymentSearch, setPaymentSearch] = useState('');
  const [paymentStatusFilter, setPaymentStatusFilter] = useState('all');
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState('');
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [updatingBooking, setUpdatingBooking] = useState(null);
  const [successMessage, setSuccessMessage] = useState('');
  const [warningMessage, setWarningMessage] = useState('');

  useEffect(() => {
    if (!error) return undefined;

    const timeoutId = window.setTimeout(() => setError(''), 6000);
    return () => window.clearTimeout(timeoutId);
  }, [error]);

  useEffect(() => {
    if (!successMessage) return undefined;

    const timeoutId = window.setTimeout(() => setSuccessMessage(''), 5000);
    return () => window.clearTimeout(timeoutId);
  }, [successMessage]);

  useEffect(() => {
    if (!warningMessage) return undefined;

    const timeoutId = window.setTimeout(() => setWarningMessage(''), 7000);
    return () => window.clearTimeout(timeoutId);
  }, [warningMessage]);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);
  const [bookingPage, setBookingPage] = useState(1);
  const [estimateBooking, setEstimateBooking] = useState(null);
  const [estimateForm, setEstimateForm] = useState({ description: '', labour_cost: '', parts_cost: '', valid_until: '' });
  const [savingEstimate, setSavingEstimate] = useState(false);
  const bookingsPerPage = 5;

  const loadBookings = useCallback(async (isRefresh = false) => {
    if (isRefresh) {
      setRefreshing(true);
    } else {
      setLoading(true);
    }

    setError('');
    setPaymentsLoaded(false);
    setPaymentsError('');

    try {
      const data = await getWorkshopBookings();
      const loadedBookings = Array.isArray(data) ? data : data.results || [];
      setBookings(loadedBookings);

      // Payment verification is required before the workshop can start repairs.
      // Keep booking loading independent so a payment API issue does not hide bookings.
      try {
        const paymentData = await getWorkshopPayments();
        setPayments(Array.isArray(paymentData) ? paymentData : paymentData.results || []);
        setPaymentsLoaded(true);
        setWarningMessage('');
      } catch (paymentRequestError) {
        setPaymentsLoaded(false);
        setPaymentsError(
          paymentRequestError.response?.data?.detail ||
          paymentRequestError.response?.data?.message ||
          'Payment status could not be verified. Refresh before attempting to start repairs.'
        );
        setWarningMessage(
          paymentRequestError.response?.data?.detail ||
          paymentRequestError.response?.data?.message ||
          'Payment status could not be verified. Refresh before attempting to start repairs.'
        );
      }

      const eligibleBookings = loadedBookings.filter((booking) => !['pending', 'cancelled'].includes(booking.status));
      const progressResults = await Promise.all(eligibleBookings.map(async (booking) => {
        try {
          return [booking.id, await getWorkshopServiceProgress(booking.id)];
        } catch {
          return [booking.id, null];
        }
      }));
      setProgressRecords(Object.fromEntries(progressResults.filter(([, record]) => record)));
    } catch (requestError) {
      setError(
        requestError.response?.data?.detail ||
        requestError.response?.data?.message ||
        'Unable to load workshop bookings. Please try again.'
      );
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    // Defer the initial request so loading-state updates happen after the
    // effect has completed.
    const timeoutId = window.setTimeout(() => {
      void loadBookings();
    }, 0);

    return () => window.clearTimeout(timeoutId);
  }, [loadBookings]);

  const loadPayments = useCallback(async (isRefresh = false) => {
    if (isRefresh) setPaymentsRefreshing(true);
    else setPaymentsLoading(true);
    setError('');
    setPaymentsLoaded(false);
    setPaymentsError('');
    try {
      const data = await getWorkshopPayments();
      setPayments(Array.isArray(data) ? data : data.results || []);
      setPaymentsLoaded(true);
    } catch (requestError) {
      const message = requestError.response?.data?.detail || requestError.response?.data?.message || 'Unable to load payment records. Please try again.';
      setPaymentsError(message);
      setError(message);
    } finally {
      setPaymentsLoading(false);
      setPaymentsRefreshing(false);
    }
  }, []);

  useEffect(() => {
    if (activeSection !== 'payments') return undefined;

    const timeoutId = window.setTimeout(() => {
      void loadPayments();
    }, 0);

    return () => window.clearTimeout(timeoutId);
  }, [activeSection, loadPayments]);

  const getBookingPaymentRecord = (bookingId) => {
    const matchingPayments = payments.filter((payment) => {
      const paymentBookingId = payment.booking_id ?? (
        typeof payment.booking === 'object' ? payment.booking?.id : payment.booking
      );
      return String(paymentBookingId) === String(bookingId);
    });

    // A reconciled successful payment remains valid even if an earlier or
    // subsequent attempt for the same booking failed or was cancelled.
    const successfulPayment = matchingPayments.find((payment) => payment.status === 'paid');
    if (successfulPayment) return successfulPayment;

    return matchingPayments.sort((first, second) => {
      const firstDate = new Date(first.created_at || 0).getTime();
      const secondDate = new Date(second.created_at || 0).getTime();
      return secondDate - firstDate;
    })[0] || null;
  };

  const bookingHasSuccessfulPayment = (bookingId) =>
    getBookingPaymentRecord(bookingId)?.status === 'paid';

  const counts = useMemo(() => ({
    total: bookings.length,
    pending: bookings.filter((booking) => booking.status === 'pending').length,
    active: bookings.filter((booking) =>
      ['confirmed', 'in_progress'].includes(booking.status)
    ).length,
    completed: bookings.filter((booking) => booking.status === 'completed').length
  }), [bookings]);

  const filteredBookings = useMemo(() => {
    const query = searchTerm.trim().toLowerCase();

    return bookings.filter((booking) => {
      const matchesStatus =
        statusFilter === 'all' || booking.status === statusFilter;

      const searchableText = [
        booking.id,
        booking.customer_name,
        booking.customer_email,
        booking.customer_phone,
        booking.vehicle_registration,
        booking.vehicle_make,
        booking.vehicle_model,
        booking.service_name
      ].filter(Boolean).join(' ').toLowerCase();

      return matchesStatus && searchableText.includes(query);
    });
  }, [bookings, searchTerm, statusFilter]);

  const totalBookingPages = Math.max(1, Math.ceil(filteredBookings.length / bookingsPerPage));
  // Keep the visible page valid when filtering reduces the result count.
  const currentBookingPage = Math.min(bookingPage, totalBookingPages);
  const paginatedBookings = filteredBookings.slice(
    (currentBookingPage - 1) * bookingsPerPage,
    currentBookingPage * bookingsPerPage
  );

  const openEstimateEditor = (booking) => {
    const estimate = booking.estimate;
    setEstimateBooking(booking);
    setEstimateForm({
      description: estimate?.description || '',
      labour_cost: estimate?.labour_cost ?? '',
      parts_cost: estimate?.parts_cost ?? '',
      valid_until: estimate?.valid_until || ''
    });
    setError('');
    setSuccessMessage('');
  };

  const handleEstimateSubmit = async (event) => {
    event.preventDefault();
    if (!estimateBooking) return;
    setSavingEstimate(true);
    setError('');
    setSuccessMessage('');
    const payload = {
      description: estimateForm.description.trim(),
      labour_cost: estimateForm.labour_cost,
      parts_cost: estimateForm.parts_cost,
      valid_until: estimateForm.valid_until || null
    };
    try {
      const savedEstimate = estimateBooking.estimate
        ? await updateWorkshopEstimate(estimateBooking.id, payload)
        : await createWorkshopEstimate(estimateBooking.id, payload);
      setBookings((current) => current.map((booking) => booking.id === estimateBooking.id
        ? { ...booking, estimate: savedEstimate, quoted_amount: savedEstimate.total_amount }
        : booking));
      setSuccessMessage(`Estimate for booking #${estimateBooking.id} saved successfully.`);
      setEstimateBooking(null);
    } catch (requestError) {
      setError(requestError.response?.data?.detail || requestError.response?.data?.message || Object.values(requestError.response?.data || {}).flat().join(' ') || 'The estimate could not be saved.');
    } finally {
      setSavingEstimate(false);
    }
  };

  const handleStatusUpdate = async (bookingId, status) => {
    setUpdatingBooking(bookingId);
    setError('');
    setSuccessMessage('');

    try {
      await updateWorkshopBookingStatus(bookingId, status);

      setBookings((currentBookings) =>
        currentBookings.map((booking) =>
          booking.id === bookingId
            ? { ...booking, status }
            : booking
        )
      );

      setSuccessMessage(`Booking #${bookingId} updated to ${statusLabels[status]}.`);
    } catch (requestError) {
      setError(
        requestError.response?.data?.detail ||
        requestError.response?.data?.message ||
        'The booking status could not be updated.'
      );
    } finally {
      setUpdatingBooking(null);
    }
  };

  const getNextServiceStage = (record, booking) => {
    const currentIndex = serviceStages.findIndex(
      ([value]) => value === record?.current_stage
    );

    if (currentIndex < 0) return null;

    let nextStage = serviceStages[currentIndex + 1];

    // Skip customer approval when the estimate has already been accepted.
    if (
      nextStage?.[0] === 'awaiting_customer_approval' &&
      booking?.estimate?.status === 'accepted'
    ) {
      nextStage = serviceStages[currentIndex + 2] || null;
    }

    return nextStage || null;
  };

  const handleProgressAdvance = async (bookingId) => {
    const record = progressRecords[bookingId];
    const booking = bookings.find((item) => item.id === bookingId);
    const nextStage = getNextServiceStage(record, booking);
    if (!nextStage) return;

    if (nextStage[0] === 'repair_in_progress') {
      if (!paymentsLoaded) {
        setError(paymentsError || 'Payment status is not verified yet. Refresh the bookings before starting repairs.');
        return;
      }
      if (!bookingHasSuccessfulPayment(bookingId)) {
        setError('Payment must be completed and confirmed before repairs can begin.');
        return;
      }
    }

    setUpdatingBooking(bookingId);
    setError('');
    setSuccessMessage('');
    try {
      const updated = await updateWorkshopServiceProgress(bookingId, {
        stage: nextStage[0],
        note: (progressNotes[bookingId] || '').trim()
      });
      setProgressRecords((current) => ({ ...current, [bookingId]: updated }));
      setProgressNotes((current) => ({ ...current, [bookingId]: '' }));
      setBookings((current) => current.map((booking) => booking.id === bookingId ? { ...booking, status: updated.status } : booking));
      setSuccessMessage(`Booking #${bookingId} progress updated: ${nextStage[1]}.`);
    } catch (requestError) {
      setError(requestError.response?.data?.detail || requestError.response?.data?.stage?.[0] || requestError.response?.data?.message || 'Service progress could not be updated.');
    } finally {
      setUpdatingBooking(null);
    }
  };

  return (
    <div className={`workshop-shell ${sidebarCollapsed ? "workshop-sidebar-collapsed" : ""} ${mobileSidebarOpen ? "workshop-mobile-open" : ""}`}>
      {(error || successMessage || warningMessage) && (
        <div className="workshop-toast-region" aria-label="Notifications">
          {error && (
            <div className="workshop-toast error" role="alert">
              <AlertCircle size={19} aria-hidden="true" />
              <span>{error}</span>
              <button type="button" onClick={() => setError('')} aria-label="Dismiss error notification">
                <XCircle size={18} />
              </button>
            </div>
          )}
          {successMessage && (
            <div className="workshop-toast success" role="status" aria-live="polite">
              <CheckCircle2 size={19} aria-hidden="true" />
              <span>{successMessage}</span>
              <button type="button" onClick={() => setSuccessMessage('')} aria-label="Dismiss success notification">
                <XCircle size={18} />
              </button>
            </div>
          )}
          {warningMessage && (
            <div className="workshop-toast warning" role="status" aria-live="polite">
              <AlertCircle size={19} aria-hidden="true" />
              <span>{warningMessage}</span>
              <button type="button" onClick={() => setWarningMessage('')} aria-label="Dismiss warning notification">
                <XCircle size={18} />
              </button>
            </div>
          )}
        </div>
      )}
      {mobileSidebarOpen && <button className="workshop-sidebar-backdrop" onClick={() => setMobileSidebarOpen(false)} aria-label="Close navigation" />}

      <aside className="workshop-sidebar">
        <div className="workshop-brand">
          <div className="workshop-brand-mark">
            <Wrench size={22} />
          </div>
          <div>
            <strong>AutoCare</strong>
            <span>WORKSHOP PORTAL</span>
          </div>
        </div>

        <button
          className="workshop-collapse-button"
          onClick={() => setSidebarCollapsed((current) => !current)}
          aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
          title={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {sidebarCollapsed ? <PanelLeftOpen size={18} /> : <PanelLeftClose size={18} />}
        </button>
        <div className="workshop-sidebar-label">WORKSPACE</div>

        <button className={`workshop-nav-item ${activeSection === 'bookings' ? 'active' : ''}`} title="Bookings" onClick={() => { setActiveSection('bookings'); setError(''); setMobileSidebarOpen(false); }}>
          <ClipboardList size={18} />
          <span>Bookings</span>
        </button>
        <button className={`workshop-nav-item ${activeSection === 'payments' ? 'active' : ''}`} title="Payments" onClick={() => { setActiveSection('payments'); setError(''); setMobileSidebarOpen(false); }}>
          <CreditCard size={18} />
          <span>Payments</span>
        </button>

        <div className="workshop-sidebar-bottom">
          <div className="workshop-staff-card">
            <div className="workshop-avatar">
              {(staff?.full_name || staff?.email || 'W').charAt(0).toUpperCase()}
            </div>
            <div className="workshop-staff-details">
              <strong>{staff?.full_name || 'Workshop staff'}</strong>
              <span>Workshop team</span>
            </div>
          </div>

          <button className="workshop-logout" onClick={onLogout}>
            <LogOut size={17} />
            <span>Sign out</span>
          </button>
        </div>
      </aside>

      <main className="workshop-main">
        <header className="workshop-topbar">
          <button
            className="workshop-mobile-toggle"
            onClick={() => {
              if (window.matchMedia("(max-width: 760px)").matches) {
                setMobileSidebarOpen(true);
              } else {
                setSidebarCollapsed((current) => !current);
              }
            }}
            aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {sidebarCollapsed ? <PanelLeftOpen size={19} /> : <PanelLeftClose size={19} />}
          </button>
          <div className="workshop-topbar-copy">
            <span className="workshop-eyebrow">WORKSHOP MANAGEMENT</span>
            <h1>{activeSection === 'bookings' ? 'Booking overview' : 'Payment records'}</h1>
            <p>{activeSection === 'bookings' ? 'Manage customer appointments and service progress.' : 'Review M-Pesa transactions and customer payment activity.'}</p>
          </div>

          <button
            className="workshop-refresh-button"
            onClick={() => activeSection === 'bookings' ? loadBookings(true) : loadPayments(true)}
            disabled={activeSection === 'bookings' ? refreshing : paymentsRefreshing}
          >
            <RefreshCw size={16} className={(activeSection === 'bookings' ? refreshing : paymentsRefreshing) ? 'workshop-spinning' : ''} />
            <span>{(activeSection === 'bookings' ? refreshing : paymentsRefreshing) ? 'Refreshing' : 'Refresh'}</span>
          </button>
        </header>

        {activeSection === 'bookings' ? (
          <>
        <section className="workshop-welcome">
          <div>
            <span>YOUR WORKSPACE</span>
            <h2>Welcome back, {(staff?.full_name || 'Team').split(' ')[0]}.</h2>
            <p>Here is what's happening with your workshop bookings.</p>
          </div>
          <div className="workshop-welcome-icon">
            <Wrench size={34} />
          </div>
        </section>

        <section className="workshop-stats">
          <article className="workshop-stat-card">
            <div className="workshop-stat-icon navy">
              <ClipboardList size={20} />
            </div>
            <span>Total bookings</span>
            <strong>{counts.total}</strong>
            <small>All customer appointments</small>
          </article>

          <article className="workshop-stat-card">
            <div className="workshop-stat-icon orange">
              <Clock3 size={20} />
            </div>
            <span>Awaiting confirmation</span>
            <strong>{counts.pending}</strong>
            <small>Require your attention</small>
          </article>

          <article className="workshop-stat-card">
            <div className="workshop-stat-icon blue">
              <Activity size={20} />
            </div>
            <span>Active services</span>
            <strong>{counts.active}</strong>
            <small>Confirmed or in progress</small>
          </article>

          <article className="workshop-stat-card">
            <div className="workshop-stat-icon green">
              <CheckCircle2 size={20} />
            </div>
            <span>Completed</span>
            <strong>{counts.completed}</strong>
            <small>Finished service bookings</small>
          </article>
        </section>

        <section className="workshop-bookings-section">
          <div className="workshop-section-heading">
            <div>
              <span className="workshop-eyebrow">CUSTOMER APPOINTMENTS</span>
              <h2>Bookings</h2>
              <p>Review requests and update their service status.</p>
            </div>
            <span className="workshop-result-count">
              {filteredBookings.length} {filteredBookings.length === 1 ? 'booking' : 'bookings'}
            </span>
          </div>

          <div className="workshop-toolbar">
            <div className="workshop-search">
              <Search size={18} />
              <input
                type="search"
                placeholder="Search customer, vehicle or service..."
                value={searchTerm}
                onChange={(event) => {
                  setSearchTerm(event.target.value);
                  setBookingPage(1);
                }}
              />
            </div>

            <div className="workshop-filter">
              <select
                value={statusFilter}
                onChange={(event) => {
                  setStatusFilter(event.target.value);
                  setBookingPage(1);
                }}
                aria-label="Filter bookings by status"
              >
                <option value="all">All statuses</option>
                <option value="pending">Pending</option>
                <option value="confirmed">Confirmed</option>
                <option value="in_progress">In progress</option>
                <option value="completed">Completed</option>
                <option value="cancelled">Cancelled</option>
              </select>
              <ChevronDown size={16} />
            </div>
          </div>

          {loading ? (
            <div className="workshop-empty-state">
              <RefreshCw className="workshop-spinning" size={25} />
              <strong>Loading bookings</strong>
              <span>Fetching the latest workshop appointments.</span>
            </div>
          ) : filteredBookings.length === 0 ? (
            <div className="workshop-empty-state">
              <CalendarDays size={30} />
              <strong>No bookings found</strong>
              <span>
                {bookings.length === 0
                  ? 'Customer bookings will appear here when they are submitted.'
                  : 'Try changing your search or status filter.'}
              </span>
            </div>
          ) : (
            <div className="workshop-booking-list">
              {paginatedBookings.map((booking) => {
                const nextStatuses = allowedTransitions[booking.status] || [];

                return (
                  <article className="workshop-booking-card" key={booking.id}>
                    <div className="workshop-booking-header">
                      <div className="workshop-booking-reference">
                        <span>BOOKING</span>
                        <strong>#{booking.id}</strong>
                      </div>
                      <span className={`workshop-status ${booking.status}`}>
                        {statusLabels[booking.status] || booking.status}
                      </span>
                    </div>

                    <div className="workshop-booking-grid">
                      <div className="workshop-detail-group">
                        <span className="workshop-detail-label">
                          <UserRound size={15} /> CUSTOMER
                        </span>
                        <strong>{booking.customer_name || 'Customer'}</strong>
                        {booking.customer_email && (
                          <span className="workshop-detail-line">
                            <Mail size={14} /> {booking.customer_email}
                          </span>
                        )}
                        {booking.customer_phone && (
                          <span className="workshop-detail-line">
                            <Phone size={14} /> {booking.customer_phone}
                          </span>
                        )}
                      </div>

                      <div className="workshop-detail-group">
                        <span className="workshop-detail-label">
                          <CarFront size={15} /> VEHICLE
                        </span>
                        <strong>
                          {[booking.vehicle_make, booking.vehicle_model].filter(Boolean).join(' ') || 'Vehicle'}
                        </strong>
                        <span className="workshop-registration">
                          {booking.vehicle_registration || 'Registration not available'}
                        </span>
                      </div>

                      <div className="workshop-detail-group">
                        <span className="workshop-detail-label">
                          <Wrench size={15} /> SERVICE
                        </span>
                        <strong>{booking.service_name || 'Service'}</strong>
                        <span className="workshop-detail-line">
                          Base price: {formatCurrency(booking.service_base_price)}
                        </span>
                        <span className="workshop-detail-line">
                          Quote: {formatCurrency(booking.quoted_amount)}
                        </span>
                        {booking.estimate && (
                          <span className="workshop-detail-line">
                            Estimate response: <strong>{booking.estimate.status}</strong>
                          </span>
                        )}
                      </div>

                      <div className="workshop-detail-group">
                        <span className="workshop-detail-label">
                          <CalendarDays size={15} /> APPOINTMENT
                        </span>
                        <strong>{formatDate(booking.preferred_date)}</strong>
                        <span className="workshop-detail-line">
                          <Clock3 size={14} /> {formatTime(booking.preferred_time)}
                        </span>
                      </div>
                    </div>

                    {booking.issue_description && (
                      <div className="workshop-issue">
                        <span>REPORTED ISSUE</span>
                        <p>{booking.issue_description}</p>
                      </div>
                    )}

                    {!['pending', 'cancelled'].includes(booking.status) && (
                      <div className="workshop-progress-panel">
                        <div className="workshop-progress-heading"><div><span>SERVICE PROGRESS</span><strong>{progressRecords[booking.id]?.current_stage_label || 'Awaiting first progress update'}</strong></div><span>{progressRecords[booking.id]?.progress_history?.length || 0} updates</span></div>
                        {progressRecords[booking.id]?.current_note && <p className="workshop-progress-note">{progressRecords[booking.id].current_note}</p>}
                        {(() => {
                          const record = progressRecords[booking.id];
                          const nextStage = getNextServiceStage(record, booking);
                          const paymentRecord = getBookingPaymentRecord(booking.id);
                          const paymentIsConfirmed = paymentRecord?.status === 'paid';
                          const paymentStatusLabel = !paymentsLoaded
                            ? (paymentsError ? 'Verification unavailable' : 'Checking payment')
                            : paymentRecord?.status
                              ? paymentRecord.status.charAt(0).toUpperCase() + paymentRecord.status.slice(1)
                              : 'Not initiated';
                          const repairRequiresPayment = nextStage?.[0] === 'repair_in_progress';
                          const repairIsBlocked = repairRequiresPayment && (!paymentsLoaded || !paymentIsConfirmed);
                          const repairButtonLabel = !paymentsLoaded
                            ? (paymentsError ? 'Payment verification unavailable' : 'Verifying payment...')
                            : 'Payment required';

                          return (
                            <>
                              <div className="workshop-booking-payment-status" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '12px', flexWrap: 'wrap', margin: '12px 0' }}>
                                <span style={{ fontSize: '0.78rem', fontWeight: 700, letterSpacing: '0.04em' }}>PAYMENT STATUS</span>
                                <span className={`workshop-payment-status ${paymentIsConfirmed ? 'paid' : paymentRecord?.status || 'pending'}`}>
                                  {paymentStatusLabel}
                                </span>
                              </div>

                              {repairRequiresPayment && !paymentIsConfirmed && (
                                <p className="workshop-progress-note" role="status">
                                  {paymentsLoaded
                                    ? 'The customer must complete payment before the workshop can start repairs.'
                                    : paymentsError || 'Checking the latest payment record. Repair progression will remain locked until payment is verified.'}
                                </p>
                              )}

                              {nextStage ? (
                                <div className="workshop-progress-actions">
                                  <input aria-label={`Progress note for booking ${booking.id}`} value={progressNotes[booking.id] || ''} onChange={(event) => setProgressNotes((current) => ({ ...current, [booking.id]: event.target.value }))} placeholder="Optional update for the customer" maxLength={2000} />
                                  <button type="button" disabled={updatingBooking === booking.id || repairIsBlocked} onClick={() => handleProgressAdvance(booking.id)}>
                                    {updatingBooking === booking.id
                                      ? 'Saving...'
                                      : repairIsBlocked
                                        ? repairButtonLabel
                                        : `Advance to ${nextStage[1]}`}
                                  </button>
                                </div>
                              ) : <span className="workshop-progress-complete">All service stages completed</span>}
                            </>
                          );
                        })()}
                      </div>
                    )}

                    <div className="workshop-booking-footer">
                      <span className="workshop-created-date">
                        Submitted {formatDate(booking.created_at?.slice(0, 10))}
                      </span>

                      <div className="workshop-status-actions">
                        <button
                          className="workshop-status-button confirmed"
                          onClick={() => openEstimateEditor(booking)}
                          disabled={booking.estimate && booking.estimate.status !== 'pending'}
                        >
                          {booking.estimate ? 'Edit estimate' : 'Create estimate'}
                        </button>
                      </div>
                      {nextStatuses.length > 0 ? (
                        <div className="workshop-status-actions">
                          {nextStatuses.map((nextStatus) => (
                            <button
                              key={nextStatus}
                              className={`workshop-status-button ${nextStatus}`}
                              disabled={updatingBooking === booking.id}
                              onClick={() => handleStatusUpdate(booking.id, nextStatus)}
                            >
                              {updatingBooking === booking.id
                                ? 'Updating...'
                                : nextStatus === 'cancelled'
                                  ? 'Cancel booking'
                                  : `Mark ${statusLabels[nextStatus].toLowerCase()}`}
                            </button>
                          ))}
                        </div>
                      ) : (
                        <span className="workshop-final-status">
                          <CheckCircle2 size={15} />
                          No further status actions
                        </span>
                      )}
                    </div>
                  </article>
                );
              })}
            </div>
          )}

          {!loading && filteredBookings.length > bookingsPerPage && (
            <div className="workshop-pagination">
              <span>Showing {(currentBookingPage - 1) * bookingsPerPage + 1}–{Math.min(currentBookingPage * bookingsPerPage, filteredBookings.length)} of {filteredBookings.length}</span>
              <div>
                <button onClick={() => setBookingPage((page) => Math.max(1, Math.min(page, totalBookingPages) - 1))} disabled={currentBookingPage === 1} aria-label="Previous bookings"><ChevronLeft size={17} /></button>
                <strong>Page {currentBookingPage} of {totalBookingPages}</strong>
                <button onClick={() => setBookingPage((page) => Math.min(totalBookingPages, Math.min(page, totalBookingPages) + 1))} disabled={currentBookingPage === totalBookingPages} aria-label="Next bookings"><ChevronRight size={17} /></button>
              </div>
            </div>
          )}
        </section>

          </>
        ) : (
          <section className="workshop-payments-section">
            <div className="workshop-section-heading">
              <div>
                <span className="workshop-eyebrow">TRANSACTION MANAGEMENT</span>
                <h2>Customer payments</h2>
                <p>Track M-Pesa payment requests, confirmed receipts and unsuccessful transactions.</p>
              </div>
              <span className="workshop-result-count">{payments.length} {payments.length === 1 ? 'record' : 'records'}</span>
            </div>
            <div className="workshop-payment-summary">
              <article><span><Wallet size={17} /> Total records</span><strong>{payments.length}</strong></article>
              <article><span><BadgeCheck size={17} /> Confirmed payments</span><strong>{payments.filter((payment) => payment.status === 'paid').length}</strong></article>
              <article><span><Clock3 size={17} /> Awaiting confirmation</span><strong>{payments.filter((payment) => payment.status === 'pending').length}</strong></article>
              <article><span><AlertCircle size={17} /> Unsuccessful</span><strong>{payments.filter((payment) => ['failed', 'cancelled'].includes(payment.status)).length}</strong></article>
            </div>
            <div className="workshop-toolbar">
              <div className="workshop-search"><Search size={18} /><input type="search" placeholder="Search receipt, customer, phone or booking..." value={paymentSearch} onChange={(event) => setPaymentSearch(event.target.value)} /></div>
              <div className="workshop-filter"><select value={paymentStatusFilter} onChange={(event) => setPaymentStatusFilter(event.target.value)} aria-label="Filter payments by status"><option value="all">All statuses</option><option value="pending">Pending</option><option value="paid">Paid</option><option value="failed">Failed</option><option value="cancelled">Cancelled</option></select><ChevronDown size={16} /></div>
            </div>
            {paymentsLoading ? (
              <div className="workshop-empty-state"><RefreshCw className="workshop-spinning" size={25} /><strong>Loading payment records</strong><span>Fetching customer payment activity.</span></div>
            ) : payments.filter((payment) => {
              const query = paymentSearch.trim().toLowerCase();
              const searchable = [payment.id, payment.booking_id, payment.customer_name, payment.customer_email, payment.phone_number, payment.mpesa_receipt_number, payment.service_name, payment.vehicle_registration].filter(Boolean).join(' ').toLowerCase();
              return (paymentStatusFilter === 'all' || payment.status === paymentStatusFilter) && searchable.includes(query);
            }).length === 0 ? (
              <div className="workshop-empty-state"><ReceiptText size={31} /><strong>No payment records found</strong><span>{payments.length ? 'Try another search or status filter.' : 'Customer M-Pesa transactions will appear here after payment requests are initiated.'}</span></div>
            ) : (
              <div className="workshop-payment-list">
                {payments.filter((payment) => {
                  const query = paymentSearch.trim().toLowerCase();
                  const searchable = [payment.id, payment.booking_id, payment.customer_name, payment.customer_email, payment.phone_number, payment.mpesa_receipt_number, payment.service_name, payment.vehicle_registration].filter(Boolean).join(' ').toLowerCase();
                  return (paymentStatusFilter === 'all' || payment.status === paymentStatusFilter) && searchable.includes(query);
                }).map((payment) => (
                  <article className="workshop-payment-card" key={payment.id}>
                    <div className="workshop-payment-card-top">
                      <div><span className="workshop-eyebrow">PAYMENT #{payment.id}</span><h3>Booking #{payment.booking_id || payment.booking}</h3></div>
                      <span className={`workshop-payment-status ${payment.status || 'pending'}`}>{payment.status || 'Unknown'}</span>
                    </div>
                    <div className="workshop-payment-details">
                      <div><span>CUSTOMER</span><strong>{payment.customer_name || payment.customer_email || 'Customer'}</strong><small>{payment.customer_email || 'Email not available'}</small></div>
                      <div><span>SERVICE / VEHICLE</span><strong>{payment.service_name || 'Vehicle service'}</strong><small>{payment.vehicle_registration || 'Vehicle not specified'}</small></div>
                      <div><span>PAYMENT METHOD</span><strong>{(payment.method || 'mpesa').toUpperCase()}</strong><small>{payment.phone_number || 'Phone not available'}</small></div>
                      <div><span>AMOUNT</span><strong className="workshop-payment-amount">{formatCurrency(payment.amount)}</strong><small>{payment.transaction_date ? `Paid ${new Date(payment.transaction_date).toLocaleString('en-KE')}` : `Created ${payment.created_at ? new Date(payment.created_at).toLocaleString('en-KE') : 'date unavailable'}`}</small></div>
                    </div>
                    <div className="workshop-payment-receipt"><ReceiptText size={16} /><span>M-Pesa receipt</span><strong>{payment.mpesa_receipt_number || (payment.status === 'pending' ? 'Awaiting Safaricom confirmation' : 'Not available')}</strong></div>
                  </article>
                ))}
              </div>
            )}
          </section>
        )}

        <footer className="workshop-footer">
          <span>AutoCare Connect</span>
          <span>Workshop management portal</span>
        </footer>
      </main>

      {estimateBooking && (
        <div className="workshop-estimate-backdrop" onMouseDown={() => !savingEstimate && setEstimateBooking(null)}>
          <section className="workshop-estimate-modal" onMouseDown={(event) => event.stopPropagation()}>
            <div className="workshop-estimate-modal-heading">
              <div>
                <span className="workshop-eyebrow">BOOKING #{estimateBooking.id}</span>
                <h2>{estimateBooking.estimate ? 'Update estimate' : 'Create estimate'}</h2>
                <p>{estimateBooking.customer_name} · {estimateBooking.service_name}</p>
              </div>
              <button type="button" onClick={() => setEstimateBooking(null)} aria-label="Close estimate form">×</button>
            </div>
            <form onSubmit={handleEstimateSubmit} className="workshop-estimate-form">
              <label>Work description<textarea rows={4} maxLength={2000} value={estimateForm.description} onChange={(event) => setEstimateForm((current) => ({ ...current, description: event.target.value }))} placeholder="Describe the recommended repairs or work..." /></label>
              <div className="workshop-estimate-fields">
                <label>Labour cost (KES)<input type="number" min="0" step="0.01" required value={estimateForm.labour_cost} onChange={(event) => setEstimateForm((current) => ({ ...current, labour_cost: event.target.value }))} /></label>
                <label>Parts cost (KES)<input type="number" min="0" step="0.01" required value={estimateForm.parts_cost} onChange={(event) => setEstimateForm((current) => ({ ...current, parts_cost: event.target.value }))} /></label>
                <label className="workshop-estimate-full">Valid until<input type="date" min={new Date().toLocaleDateString('en-CA')} value={estimateForm.valid_until} onChange={(event) => setEstimateForm((current) => ({ ...current, valid_until: event.target.value }))} /></label>
              </div>
              <div className="workshop-estimate-total"><span>Calculated estimate total</span><strong>KES {(Number(estimateForm.labour_cost || 0) + Number(estimateForm.parts_cost || 0)).toLocaleString('en-KE', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</strong><small>The backend recalculates and validates this total when saved.</small></div>
              <div className="workshop-estimate-actions">
                <button type="button" className="workshop-estimate-cancel" onClick={() => setEstimateBooking(null)} disabled={savingEstimate}>Cancel</button>
                <button type="submit" className="workshop-estimate-save" disabled={savingEstimate}>{savingEstimate ? 'Saving...' : 'Save estimate'}</button>
              </div>
            </form>
          </section>
        </div>
      )}
    </div>
  );
}

export default WorkshopDashboard;
