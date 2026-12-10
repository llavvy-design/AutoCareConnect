
import { useEffect, useRef, useState } from 'react';
import {
  Camera,
  CheckCircle2,
  Eye,
  EyeOff,
  LockKeyhole,
  Mail,
  Phone,
  Save,
  ShieldCheck,
  Trash2,
  Upload,
  UserRound,
  X,
} from 'lucide-react';
import {
  changeCustomerPassword,
  getCustomerProfile,
  removeCustomerProfilePhoto,
  updateCustomerProfile,
  uploadCustomerProfilePhoto,
} from './services/api';
import './CustomerProfileSettings.css';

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
      const message = Array.isArray(value) ? value.join(' ') : String(value);
      return `${field.replaceAll('_', ' ')}: ${message}`;
    })
    .join(' ');
}

function CustomerProfileSettings({ customer, onCustomerUpdated }) {
  const photoInput = useRef(null);

  const [profile, setProfile] = useState(customer);
  const [form, setForm] = useState({
    full_name: customer.full_name || '',
    phone_number: customer.phone_number || '',
  });
  const [passwordForm, setPasswordForm] = useState({
    current_password: '',
    new_password: '',
    confirm_password: '',
  });
  const [showPasswords, setShowPasswords] = useState(false);
  const [loading, setLoading] = useState(true);
  const [savingProfile, setSavingProfile] = useState(false);
  const [savingPhoto, setSavingPhoto] = useState(false);
  const [savingPassword, setSavingPassword] = useState(false);
  const [removingPhoto, setRemovingPhoto] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  useEffect(() => {
    let active = true;

    getCustomerProfile()
      .then((data) => {
        if (!active) return;

        setProfile(data);
        setForm({
          full_name: data.full_name || '',
          phone_number: data.phone_number || '',
        });
        onCustomerUpdated?.(data);
      })
      .catch((requestError) => {
        if (active) {
          setError(getErrorMessage(requestError));
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [onCustomerUpdated]);

  const updateForm = (event) => {
    const { name, value } = event.target;

    setForm((current) => ({
      ...current,
      [name]: value,
    }));

    setError('');
    setSuccess('');
  };

  const updatePasswordForm = (event) => {
    const { name, value } = event.target;

    setPasswordForm((current) => ({
      ...current,
      [name]: value,
    }));

    setError('');
    setSuccess('');
  };

  const applyProfile = (data) => {
    setProfile(data);
    setForm({
      full_name: data.full_name || '',
      phone_number: data.phone_number || '',
    });
    onCustomerUpdated?.(data);
  };

  const handleProfileSave = async (event) => {
    event.preventDefault();
    setError('');
    setSuccess('');
    setSavingProfile(true);

    try {
      const response = await updateCustomerProfile({
        full_name: form.full_name.trim(),
        phone_number: form.phone_number.trim(),
      });

      applyProfile(response.customer);
      setSuccess(response.message || 'Your profile has been updated.');
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    } finally {
      setSavingProfile(false);
    }
  };

  const handlePhotoChange = async (event) => {
    const file = event.target.files?.[0];

    if (!file) return;

    setError('');
    setSuccess('');

    const allowedTypes = ['image/jpeg', 'image/png', 'image/webp'];

    if (!allowedTypes.includes(file.type)) {
      setError('Choose a JPG, PNG, or WebP image.');
      event.target.value = '';
      return;
    }

    if (file.size > 5 * 1024 * 1024) {
      setError('Your profile photo must be 5 MB or smaller.');
      event.target.value = '';
      return;
    }

    setSavingPhoto(true);

    try {
      const response = await uploadCustomerProfilePhoto(file);
      applyProfile(response.customer);
      setSuccess(response.message || 'Your profile photo has been updated.');
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    } finally {
      setSavingPhoto(false);
      event.target.value = '';
    }
  };

  const handlePhotoRemove = async () => {
    setError('');
    setSuccess('');
    setRemovingPhoto(true);

    try {
      const response = await removeCustomerProfilePhoto();
      applyProfile(response.customer);
      setSuccess(response.message || 'Your profile photo has been removed.');
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    } finally {
      setRemovingPhoto(false);
    }
  };

  const handlePasswordChange = async (event) => {
    event.preventDefault();
    setError('');
    setSuccess('');

    if (passwordForm.new_password !== passwordForm.confirm_password) {
      setError('Your new passwords do not match.');
      return;
    }

    setSavingPassword(true);

    try {
      const response = await changeCustomerPassword(passwordForm);

      setPasswordForm({
        current_password: '',
        new_password: '',
        confirm_password: '',
      });

      setSuccess(response.message || 'Your password has been changed.');
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    } finally {
      setSavingPassword(false);
    }
  };

  const initials = (profile?.full_name || 'Customer')
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join('');

  if (loading) {
    return (
      <section className="profile-settings-page">
        <div className="profile-settings-loading">Loading your profile...</div>
      </section>
    );
  }

  return (
    <section className="profile-settings-page">
      <div className="profile-settings-heading">
        <div>
          <span className="dashboard-eyebrow">ACCOUNT INFORMATION</span>
          <h1>Profile & Settings</h1>
          <p>Manage your personal information and account security.</p>
        </div>
        <div className="profile-security-note">
          <ShieldCheck size={18} />
          <span>Your account is protected</span>
        </div>
      </div>

      {error && (
        <div className="profile-feedback profile-feedback-error" role="alert">
          <X size={18} />
          <span>{error}</span>
        </div>
      )}

      {success && (
        <div className="profile-feedback profile-feedback-success" role="status">
          <CheckCircle2 size={18} />
          <span>{success}</span>
        </div>
      )}

      <div className="profile-settings-grid">
        <div className="profile-settings-main">
          <article className="profile-settings-card">
            <div className="profile-card-heading">
              <div className="profile-section-icon">
                <UserRound size={20} />
              </div>
              <div>
                <h2>Personal information</h2>
                <p>Keep your contact details up to date.</p>
              </div>
            </div>

            <div className="profile-photo-area">
              <div className="profile-photo">
                {profile?.profile_photo ? (
                  <img src={profile.profile_photo} alt="Your profile" />
                ) : (
                  <span>{initials}</span>
                )}
              </div>

              <div className="profile-photo-copy">
                <strong>Profile photo</strong>
                <span>JPG, PNG or WebP. Maximum size: 5 MB.</span>
                <div className="profile-photo-actions">
                  <button
                    type="button"
                    className="profile-upload-button"
                    onClick={() => photoInput.current?.click()}
                    disabled={savingPhoto || removingPhoto}
                  >
                    <Camera size={16} />
                    {savingPhoto ? 'Uploading...' : 'Upload photo'}
                  </button>

                  {profile?.profile_photo && (
                    <button
                      type="button"
                      className="profile-remove-button"
                      onClick={handlePhotoRemove}
                      disabled={savingPhoto || removingPhoto}
                    >
                      <Trash2 size={15} />
                      {removingPhoto ? 'Removing...' : 'Remove'}
                    </button>
                  )}
                </div>
                <input
                  ref={photoInput}
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  onChange={handlePhotoChange}
                  hidden
                />
              </div>
            </div>

            <form className="profile-settings-form" onSubmit={handleProfileSave}>
              <label className="profile-field">
                <span>Full name</span>
                <div className="profile-input-wrap">
                  <UserRound size={17} />
                  <input
                    type="text"
                    name="full_name"
                    value={form.full_name}
                    onChange={updateForm}
                    placeholder="Enter your full name"
                    maxLength={150}
                    required
                  />
                </div>
              </label>

              <label className="profile-field">
                <span>Email address</span>
                <div className="profile-input-wrap profile-input-disabled">
                  <Mail size={17} />
                  <input
                    type="email"
                    value={profile?.email || ''}
                    readOnly
                    disabled
                  />
                  <LockKeyhole size={15} />
                </div>
                <small>Email address cannot be changed here.</small>
              </label>

              <label className="profile-field">
                <span>Phone number</span>
                <div className="profile-input-wrap">
                  <Phone size={17} />
                  <input
                    type="tel"
                    name="phone_number"
                    value={form.phone_number}
                    onChange={updateForm}
                    placeholder="e.g. 0712345678"
                    maxLength={20}
                  />
                </div>
              </label>

              <div className="profile-form-footer">
                <span>Changes are saved to your customer account.</span>
                <button
                  type="submit"
                  className="profile-save-button"
                  disabled={savingProfile}
                >
                  <Save size={16} />
                  {savingProfile ? 'Saving...' : 'Save changes'}
                </button>
              </div>
            </form>
          </article>

          <article className="profile-settings-card">
            <div className="profile-card-heading">
              <div className="profile-section-icon">
                <LockKeyhole size={20} />
              </div>
              <div>
                <h2>Change password</h2>
                <p>Use a strong password to protect your account.</p>
              </div>
            </div>

            <form className="profile-settings-form" onSubmit={handlePasswordChange}>
              <label className="profile-field">
                <span>Current password</span>
                <div className="profile-input-wrap">
                  <LockKeyhole size={17} />
                  <input
                    type={showPasswords ? 'text' : 'password'}
                    name="current_password"
                    value={passwordForm.current_password}
                    onChange={updatePasswordForm}
                    autoComplete="current-password"
                    required
                  />
                  <button
                    type="button"
                    className="profile-password-toggle"
                    onClick={() => setShowPasswords((value) => !value)}
                    aria-label={showPasswords ? 'Hide passwords' : 'Show passwords'}
                  >
                    {showPasswords ? <EyeOff size={17} /> : <Eye size={17} />}
                  </button>
                </div>
              </label>

              <label className="profile-field">
                <span>New password</span>
                <div className="profile-input-wrap">
                  <LockKeyhole size={17} />
                  <input
                    type={showPasswords ? 'text' : 'password'}
                    name="new_password"
                    value={passwordForm.new_password}
                    onChange={updatePasswordForm}
                    autoComplete="new-password"
                    required
                  />
                </div>
              </label>

              <label className="profile-field">
                <span>Confirm new password</span>
                <div className="profile-input-wrap">
                  <LockKeyhole size={17} />
                  <input
                    type={showPasswords ? 'text' : 'password'}
                    name="confirm_password"
                    value={passwordForm.confirm_password}
                    onChange={updatePasswordForm}
                    autoComplete="new-password"
                    required
                  />
                </div>
              </label>

              <div className="profile-form-footer">
                <span>You'll need your current password to make this change.</span>
                <button
                  type="submit"
                  className="profile-save-button"
                  disabled={savingPassword}
                >
                  <ShieldCheck size={16} />
                  {savingPassword ? 'Updating...' : 'Update password'}
                </button>
              </div>
            </form>
          </article>
        </div>

        <aside className="profile-settings-aside">
          <article className="profile-account-card">
            <div className="profile-account-icon">
              <ShieldCheck size={23} />
            </div>
            <span className="profile-account-label">ACCOUNT STATUS</span>
            <h3>Customer account</h3>
            <p>Your account gives you access to vehicle management, bookings, estimates and payments.</p>
            <div className="profile-account-divider" />
            <div className="profile-account-detail">
              <CheckCircle2 size={16} />
              <span>Authenticated account</span>
            </div>
            <div className="profile-account-detail">
              <CheckCircle2 size={16} />
              <span>Personal profile enabled</span>
            </div>
          </article>

          <article className="profile-help-card">
            <div className="profile-help-icon">
              <Upload size={19} />
            </div>
            <h3>Keep your details current</h3>
            <p>Accurate contact information helps workshops reach you about bookings and vehicle services.</p>
          </article>
        </aside>
      </div>
    </section>
  );
}

export default CustomerProfileSettings;
