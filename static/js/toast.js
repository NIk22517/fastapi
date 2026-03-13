const toastContainer = document.getElementById("toast-container");

const showToast = ({ message = "", type = "success", duration = 3000 }) => {
  const toast = document.createElement("div");

  const styles = {
    success: "bg-green-500",
    error: "bg-red-500",
    info: "bg-blue-500",
  };

  toast.className = `
      ${styles[type] || styles.info}
      text-white px-4 py-3 rounded shadow-lg
      flex items-center gap-3
      animate-[fadeIn_.3s_ease]
    `;

  toast.innerHTML = `
      <span>${message}</span>
      <button class="ml-auto text-white font-bold">✕</button>
    `;

  toastContainer.appendChild(toast);

  const removeToast = () => {
    toast.classList.add("opacity-0");
    setTimeout(() => toast.remove(), 300);
  };

  toast.querySelector("button").onclick = removeToast;

  setTimeout(removeToast, duration);
};

const getErrorMessage = (error) => {
  if (!error) return "An error occurred. Please try again.";

  console.log(error, "error");

  const detail = error.detail ?? error;

  if (typeof detail === "string") {
    return detail;
  }

  if (Array.isArray(detail)) {
    return detail.map((err) => err.msg || err.message).join(". ");
  }

  if (detail?.message) {
    return detail.message;
  }

  return "An error occurred. Please try again.";
};

// make global
window.toast = {
  success: (msg) => showToast({ message: msg, type: "success" }),
  error: (msg) => showToast({ message: getErrorMessage(msg), type: "error" }),
  info: (msg) => showToast({ message: msg, type: "info" }),
};
