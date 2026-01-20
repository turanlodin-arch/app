import { clsx } from "clsx"
import { twMerge } from "tailwind-merge"

export function cn(...inputs) {
  return twMerge(clsx(inputs))
}

export function formatDate(dateString) {
  if (!dateString) return '';
  const date = new Date(dateString);
  return new Intl.DateTimeFormat('nl-NL', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  }).format(date);
}

export function formatDateShort(dateString) {
  if (!dateString) return '';
  const date = new Date(dateString);
  return new Intl.DateTimeFormat('nl-NL', {
    day: 'numeric',
    month: 'short',
    year: 'numeric'
  }).format(date);
}

export function getStatusColor(status) {
  const colors = {
    concept: 'bg-slate-100 text-slate-700',
    in_progress: 'bg-blue-100 text-blue-700',
    completed: 'bg-emerald-100 text-emerald-700'
  };
  return colors[status] || colors.concept;
}

export function getValidationLabelColor(label) {
  const colors = {
    OK: 'status-ok',
    WAARSCHUWING: 'status-warning',
    BLOKKADE: 'status-blocked'
  };
  return colors[label] || '';
}

export function getDomainColor(domain) {
  const colors = {
    Jeugd: 'bg-purple-100 text-purple-700',
    Wmo: 'bg-blue-100 text-blue-700',
    Schulden: 'bg-amber-100 text-amber-700',
    BW: 'bg-teal-100 text-teal-700',
    Werk: 'bg-green-100 text-green-700',
    Onderwijs: 'bg-indigo-100 text-indigo-700',
    Veiligheid: 'bg-red-100 text-red-700',
    Anders: 'bg-slate-100 text-slate-700'
  };
  return colors[domain] || colors.Anders;
}

export function truncate(str, length = 100) {
  if (!str) return '';
  if (str.length <= length) return str;
  return str.slice(0, length) + '...';
}
