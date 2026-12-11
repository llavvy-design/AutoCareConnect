import axios from 'axios';

const configuredApiBaseUrl = import.meta.env.VITE_API_BASE_URL?.trim();
const API_BASE_URL = configuredApiBaseUrl
  ? `${configuredApiBaseUrl.replace(/\/+$/, '')}/`
  : 'http://127.0.0.1:8000/api/';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});

const saveTokens = (access, refresh) => {
  if (typeof access === 'string' && access.length > 0) {
    localStorage.setItem('accessToken', access);
  }

  if (typeof refresh === 'string' && refresh.length > 0) {
    localStorage.setItem('refreshToken', refresh);
  }
};

export const logoutCustomer = () => {
  localStorage.removeItem('accessToken');
  localStorage.removeItem('refreshToken');
  localStorage.removeItem('accountType');
  localStorage.removeItem('workshopStaff');
};

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('accessToken');

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    const requestUrl = originalRequest?.url || '';

    const isAuthenticationRequest =
      requestUrl.includes('accounts/login/') ||
      requestUrl.includes('accounts/register/') ||
      requestUrl.includes('accounts/workshop/login/') ||
      requestUrl.includes('accounts/token/refresh/');

    if (
      error.response?.status !== 401 ||
      !originalRequest ||
      originalRequest._retry ||
      isAuthenticationRequest
    ) {
      return Promise.reject(error);
    }

    const refreshToken = localStorage.getItem('refreshToken');

    if (!refreshToken) {
      logoutCustomer();
      return Promise.reject(error);
    }

    originalRequest._retry = true;

    try {
      const response = await axios.post(
        `${API_BASE_URL}accounts/token/refresh/`,
        { refresh: refreshToken },
        {
          headers: {
            'Content-Type': 'application/json',
          },
        }
      );

      saveTokens(response.data.access, response.data.refresh);

      originalRequest.headers.Authorization = `Bearer ${response.data.access}`;

      return api(originalRequest);
    } catch (refreshError) {
      logoutCustomer();
      return Promise.reject(refreshError);
    }
  }
);

export const checkBackendConnection = async () => {
  const response = await api.get('');
  return response.data;
};

export const registerCustomer = async (customerData) => {
  const response = await api.post('accounts/register/', customerData);

  saveTokens(
    response.data.tokens.access,
    response.data.tokens.refresh
  );

  return response.data;
};

export const loginCustomer = async (credentials) => {
  const response = await api.post('accounts/login/', credentials);

  saveTokens(
    response.data.tokens.access,
    response.data.tokens.refresh
  );

  return response.data;
};

export const loginWorkshopStaff = async (credentials) => {
  const response = await api.post(
    'accounts/workshop/login/',
    credentials
  );

  saveTokens(
    response.data.tokens.access,
    response.data.tokens.refresh
  );

  return response.data;
};

export const getCustomerEstimates = async () => {
  const response = await api.get('bookings/estimates/');
  return response.data;
};

export const decideCustomerEstimate = async (id, status) => {
  const response = await api.patch(`bookings/estimates/${id}/decision/`, { status });
  return response.data;
};

export const getWorkshopEstimate = async (bookingId) => {
  const response = await api.get(`bookings/workshop/${bookingId}/estimate/`);
  return response.data;
};

export const createWorkshopEstimate = async (bookingId, estimateData) => {
  const response = await api.post(`bookings/workshop/${bookingId}/estimate/`, estimateData);
  return response.data;
};

export const updateWorkshopEstimate = async (bookingId, estimateData) => {
  const response = await api.patch(`bookings/workshop/${bookingId}/estimate/`, estimateData);
  return response.data;
};

export const getWorkshopBookings = async () => {
  const response = await api.get('bookings/workshop/');
  return response.data;
};

export const updateWorkshopBookingStatus = async (id, status) => {
  const response = await api.patch(
    `bookings/workshop/${id}/status/`,
    { status }
  );

  return response.data;
};

export const getCurrentCustomer = async () => {
  const response = await api.get('accounts/me/');
  return response.data.customer;
};

export const getVehicles = async () => {
  const response = await api.get('vehicles/');
  return response.data;
};

export const createVehicle = async (vehicleData) => {
  const response = await api.post('vehicles/', vehicleData);
  return response.data;
};

export const updateVehicle = async (id, vehicleData) => {
  const response = await api.patch(
    `vehicles/${id}/`,
    vehicleData
  );

  return response.data;
};

export const deleteVehicle = async (id) => {
  const response = await api.delete(`vehicles/${id}/`);
  return response.data;
};

export const getServices = async () => {
  const response = await api.get('services/');
  return response.data;
};

export const getCustomerServiceTracking = async () => {
  const response = await api.get('bookings/tracking/');
  return response.data;
};

export const getWorkshopServiceProgress = async (bookingId) => {
  const response = await api.get(`bookings/workshop/${bookingId}/progress/`);
  return response.data;
};

export const updateWorkshopServiceProgress = async (bookingId, progressData) => {
  const response = await api.post(`bookings/workshop/${bookingId}/progress/`, progressData);
  return response.data;
};

export const getBookings = async () => {
  const response = await api.get('bookings/');
  return response.data;
};

export const createBooking = async (bookingData) => {
  const response = await api.post('bookings/', bookingData);
  return response.data;
};

export const getBooking = async (id) => {
  const response = await api.get(`bookings/${id}/`);
  return response.data;
};

export const getCustomerPayments = async () => {
  const response = await api.get('payments/');
  return response.data;
};

export const getCustomerPaymentStatus = async (paymentId) => {
  const response = await api.get(`payments/${paymentId}/status/`);
  return response.data;
};

export const startMpesaPayment = async (bookingId, phoneNumber) => {
  const response = await api.post('payments/stk-push/', {
    booking_id: bookingId,
    phone_number: phoneNumber,
  });

  return response.data;
};

export const getWorkshopPayments = async () => {
  const response = await api.get('payments/workshop/');
  return response.data;
};


export const getCustomerProfile = async () => {
  const response = await api.get('accounts/profile/');
  return response.data.customer;
};

export const updateCustomerProfile = async (profileData) => {
  const response = await api.patch('accounts/profile/', profileData);
  return response.data;
};

export const uploadCustomerProfilePhoto = async (photo) => {
  const formData = new FormData();
  formData.append('profile_photo', photo);

  const response = await api.post('accounts/profile/photo/', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });

  return response.data;
};

export const removeCustomerProfilePhoto = async () => {
  const response = await api.delete('accounts/profile/photo/');
  return response.data;
};

export const changeCustomerPassword = async (passwordData) => {
  const response = await api.post('accounts/profile/password/', passwordData);
  return response.data;
};

export default api;


export const createContactEnquiry = async (enquiryData) => {
  const response = await api.post('contact/enquiries/', enquiryData);
  return response.data;
};
