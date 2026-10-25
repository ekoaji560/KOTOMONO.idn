// Auto-dismiss flash toast messages
document.addEventListener('DOMContentLoaded', () => {
  const toasts = document.querySelectorAll('.toast');
  toasts.forEach((toast, i) => {
    setTimeout(() => {
      toast.classList.add('hide');
      setTimeout(() => toast.remove(), 500);
    }, 3500 + i * 400);
  });
});

// Make file upload show filename preview (nice UX)
document.querySelectorAll('input[type=file]').forEach(input => {
  input.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) {
      input.setAttribute('data-filename', file.name);
    }
  });
});