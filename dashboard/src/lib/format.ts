const numberFormatter = new Intl.NumberFormat('en-HK', {
  maximumFractionDigits: 2,
});

const preciseFormatter = new Intl.NumberFormat('en-HK', {
  maximumFractionDigits: 3,
});

const dateFormatter = new Intl.DateTimeFormat('en-HK', {
  day: 'numeric',
  month: 'short',
  year: 'numeric',
  timeZone: 'UTC',
});

const shortDateFormatter = new Intl.DateTimeFormat('en-HK', {
  day: 'numeric',
  month: 'short',
  timeZone: 'UTC',
});

export function formatNumber(value: number, precise = false): string {
  return (precise ? preciseFormatter : numberFormatter).format(value);
}

export function formatPercent(value: number): string {
  return `${numberFormatter.format(value)}%`;
}

export function formatSignedMinutes(value: number): string {
  if (Math.abs(value) < 0.005) {
    return '0 min';
  }
  return `${value > 0 ? '+' : '−'}${formatNumber(Math.abs(value))} min`;
}

export function formatDate(value: string): string {
  return dateFormatter.format(new Date(value));
}

export function formatShortDate(value: string): string {
  return shortDateFormatter.format(new Date(value));
}

export function formatDateRange(start: string, end: string): string {
  return `${formatDate(start)} – ${formatDate(end)}`;
}

export function formatTime(value: string): string {
  return new Intl.DateTimeFormat('en-HK', {
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
    timeZone: 'UTC',
  }).format(new Date(value));
}
