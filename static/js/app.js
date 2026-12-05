(function () {
  "use strict";

  var THEME_KEY = "sigaa-flow-theme";
  var VIEW_KEY = "sigaa-flow-view";

  function normalizeText(value) {
    return (value || "")
      .toLocaleLowerCase("pt-BR")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "");
  }

  function initTheme() {
    var root = document.getElementById("app-root");
    var toggle = document.querySelector("[data-theme-toggle]");
    if (!root) return;

    function getCurrentTheme() {
      var saved = null;
      try {
        saved = localStorage.getItem(THEME_KEY);
      } catch (e) {}
      if (saved === "light" || saved === "dark") {
        return saved;
      }
      return document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
    }

    function applyTheme(theme) {
      document.documentElement.setAttribute("data-theme", theme);
      root.setAttribute("data-theme", theme);
      try {
        localStorage.setItem(THEME_KEY, theme);
      } catch (e) {}
      if (toggle) {
        toggle.setAttribute("aria-pressed", theme === "dark" ? "true" : "false");
        var lightIcon = toggle.querySelector('[data-theme-icon="light"]');
        var darkIcon = toggle.querySelector('[data-theme-icon="dark"]');
        if (lightIcon) lightIcon.classList.toggle("active", theme === "light");
        if (darkIcon) darkIcon.classList.toggle("active", theme === "dark");
      }
    }

    applyTheme(getCurrentTheme());

    if (toggle) {
      toggle.addEventListener("click", function () {
        var next = getCurrentTheme() === "dark" ? "light" : "dark";
        applyTheme(next);
      });
    }
  }

  function initMobileMenu() {
    var toggle = document.querySelector("[data-mobile-menu-toggle]");
    var drawer = document.getElementById("mobile-nav-drawer");
    if (!toggle || !drawer) return;

    toggle.addEventListener("click", function () {
      var isHidden = drawer.hasAttribute("hidden");
      if (isHidden) {
        drawer.removeAttribute("hidden");
        toggle.setAttribute("aria-expanded", "true");
      } else {
        drawer.setAttribute("hidden", "");
        toggle.setAttribute("aria-expanded", "false");
      }
    });
  }

  function initGuideModal() {
    var backdrop = document.getElementById("guide-modal-backdrop");
    var modal = document.getElementById("guide-modal");
    if (!backdrop || !modal) return;

    var lastTrigger = null;

    function closeModal() {
      backdrop.setAttribute("hidden", "");
      document.body.style.overflow = "";
      if (lastTrigger && typeof lastTrigger.focus === "function") {
        lastTrigger.focus();
      }
    }

    function openModal(trigger) {
      lastTrigger = trigger || null;
      backdrop.removeAttribute("hidden");
      document.body.style.overflow = "hidden";
      var closeBtn = modal.querySelector("[data-close-guide]");
      if (closeBtn) closeBtn.focus();
    }

    document.querySelectorAll("[data-open-guide]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var drawer = document.getElementById("mobile-nav-drawer");
        var menuBtn = document.querySelector("[data-mobile-menu-toggle]");
        if (drawer && !drawer.hasAttribute("hidden")) {
          drawer.setAttribute("hidden", "");
          if (menuBtn) menuBtn.setAttribute("aria-expanded", "false");
        }
        openModal(btn);
      });
    });

    document.querySelectorAll("[data-close-guide]").forEach(function (btn) {
      btn.addEventListener("click", closeModal);
    });

    backdrop.addEventListener("mousedown", function (event) {
      if (event.target === backdrop) {
        closeModal();
      }
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && !backdrop.hasAttribute("hidden")) {
        closeModal();
      }
    });
  }

  function initLoginForm() {
    var form = document.getElementById("login-form");
    var submitBtn = document.getElementById("login-submit-btn");
    if (!form || !submitBtn) return;

    const usuario = form.elements.usuario;
    usuario.addEventListener("input", function () {
      const value = usuario.value;
      if (!/[^0-9]/.test(value)) return;
      const position = value.slice(0, usuario.selectionStart).replace(/[^0-9]/g, "").length;
      usuario.value = value.replace(/[^0-9]/g, "");
      usuario.setSelectionRange(position, position);
    });

    const senha = form.elements.senha;
    const toggle = document.getElementById("password-toggle");
    function setVisible(visible) {
      senha.type = visible ? "text" : "password";
      toggle.textContent = visible ? "Ocultar senha" : "Mostrar senha";
    }
    toggle.hidden = false;
    toggle.addEventListener("click", () => setVisible(senha.type === "password"));
    window.addEventListener("pagehide", () => setVisible(false));

    form.addEventListener("submit", function () {
      setVisible(false);
      var label = submitBtn.querySelector(".btn-label");
      var loading = submitBtn.querySelector(".btn-loading");
      submitBtn.disabled = true;
      if (label) label.setAttribute("hidden", "");
      if (loading) loading.removeAttribute("hidden");
    });
  }

  function initRefreshForms() {
    var forms = document.querySelectorAll("[data-refresh-form]");
    var loadingPanel = document.getElementById("dashboard-loading");
    var contentPanel = document.getElementById("dashboard-content");

    forms.forEach(function (form) {
      form.addEventListener("submit", function () {
        var btn = form.querySelector('button[type="submit"]');
        if (btn) btn.disabled = true;
        if (loadingPanel && contentPanel) {
          contentPanel.setAttribute("hidden", "");
          loadingPanel.removeAttribute("hidden");
        }
      });
    });
  }

  function initDashboardViewAndFilters() {
    var viewButtons = document.querySelectorAll("[data-view-btn]");
    var viewCards = document.getElementById("view-cards");
    var viewTable = document.getElementById("view-table");
    var searchInput = document.getElementById("subject-search-input");
    var clearSearchBtn = document.getElementById("subject-search-clear");
    var filterChips = document.querySelectorAll("[data-filter-chip]");
    var resultCountEl = document.getElementById("filter-result-count");
    var emptyFilterEl = document.getElementById("filter-empty");
    var clearFiltersBtn = document.getElementById("clear-filters-btn");

    if (!viewCards || !viewTable) return;

    var cards = Array.prototype.slice.call(document.querySelectorAll("[data-subject-card]"));
    var rows = Array.prototype.slice.call(document.querySelectorAll("[data-subject-row]"));
    var currentView = "cards";
    var currentFilter = "all";

    try {
      var savedView = localStorage.getItem(VIEW_KEY);
      if (savedView === "cards" || savedView === "table") {
        currentView = savedView;
      }
    } catch (e) {}

    function matchesFilter(el, filter, queryNorm) {
      var nameNorm = normalizeText(el.getAttribute("data-name") || "");
      var matchesQuery = !queryNorm || nameNorm.indexOf(queryNorm) !== -1;
      if (!matchesQuery) return false;
      if (filter === "pending") return el.getAttribute("data-pending") === "true";
      if (filter === "attendance") return el.getAttribute("data-attendance") === "true";
      if (filter === "no-grade") return el.getAttribute("data-no-grade") === "true";
      return true;
    }

    function applyFiltersAndView() {
      var queryRaw = searchInput ? searchInput.value.trim() : "";
      var queryNorm = normalizeText(queryRaw);

      if (clearSearchBtn) {
        if (queryRaw.length > 0) {
          clearSearchBtn.removeAttribute("hidden");
        } else {
          clearSearchBtn.setAttribute("hidden", "");
        }
      }

      var visibleCount = 0;
      cards.forEach(function (card) {
        var visible = matchesFilter(card, currentFilter, queryNorm);
        if (visible) {
          card.removeAttribute("hidden");
          visibleCount += 1;
        } else {
          card.setAttribute("hidden", "");
        }
      });

      rows.forEach(function (row) {
        var visible = matchesFilter(row, currentFilter, queryNorm);
        if (visible) {
          row.removeAttribute("hidden");
        } else {
          row.setAttribute("hidden", "");
        }
      });

      if (resultCountEl) {
        resultCountEl.textContent =
          visibleCount + (visibleCount === 1 ? " disciplina" : " disciplinas");
      }

      var isEmpty = visibleCount === 0;
      if (emptyFilterEl) {
        if (isEmpty) {
          emptyFilterEl.removeAttribute("hidden");
        } else {
          emptyFilterEl.setAttribute("hidden", "");
        }
      }

      if (isEmpty) {
        viewCards.setAttribute("hidden", "");
        viewTable.setAttribute("hidden", "");
      } else if (currentView === "table") {
        viewCards.setAttribute("hidden", "");
        viewTable.removeAttribute("hidden");
      } else {
        viewTable.setAttribute("hidden", "");
        viewCards.removeAttribute("hidden");
      }

      viewButtons.forEach(function (btn) {
        var active = btn.getAttribute("data-view-btn") === currentView;
        btn.classList.toggle("active", active);
        btn.setAttribute("aria-pressed", active ? "true" : "false");
      });

      filterChips.forEach(function (chip) {
        var active = chip.getAttribute("data-filter-chip") === currentFilter;
        chip.classList.toggle("active", active);
        chip.setAttribute("aria-pressed", active ? "true" : "false");
      });
    }

    viewButtons.forEach(function (btn) {
      btn.addEventListener("click", function () {
        currentView = btn.getAttribute("data-view-btn") || "cards";
        try {
          localStorage.setItem(VIEW_KEY, currentView);
        } catch (e) {}
        applyFiltersAndView();
      });
    });

    filterChips.forEach(function (chip) {
      chip.addEventListener("click", function () {
        currentFilter = chip.getAttribute("data-filter-chip") || "all";
        applyFiltersAndView();
      });
    });

    if (searchInput) {
      searchInput.addEventListener("input", applyFiltersAndView);
    }

    if (clearSearchBtn && searchInput) {
      clearSearchBtn.addEventListener("click", function () {
        searchInput.value = "";
        searchInput.focus();
        applyFiltersAndView();
      });
    }

    if (clearFiltersBtn) {
      clearFiltersBtn.addEventListener("click", function () {
        currentFilter = "all";
        if (searchInput) searchInput.value = "";
        applyFiltersAndView();
      });
    }

    applyFiltersAndView();
  }

  function initMobileCollapsibles() {
    var isMobile = window.matchMedia && window.matchMedia("(max-width: 768px)").matches;

    var metricsBtn = document.querySelector("[data-toggle-metrics]");
    var metricsGrid = document.getElementById("metrics-grid");
    if (metricsBtn && metricsGrid) {
      function setMetricsExpanded(expanded) {
        metricsBtn.setAttribute("aria-expanded", expanded ? "true" : "false");
        metricsGrid.classList.toggle("is-collapsed", !expanded);
      }
      setMetricsExpanded(!isMobile);
      metricsBtn.addEventListener("click", function () {
        var expanded = metricsBtn.getAttribute("aria-expanded") === "true";
        setMetricsExpanded(!expanded);
      });
    }

    var filterBtn = document.querySelector("[data-toggle-filters]");
    var filterBar = document.getElementById("filter-chips-bar");
    if (filterBtn && filterBar) {
      function setFiltersExpanded(expanded) {
        filterBtn.setAttribute("aria-expanded", expanded ? "true" : "false");
        filterBar.classList.toggle("is-collapsed", !expanded);
      }
      setFiltersExpanded(!isMobile);
      filterBtn.addEventListener("click", function () {
        var expanded = filterBtn.getAttribute("aria-expanded") === "true";
        setFiltersExpanded(!expanded);
      });
    }

    var cards = Array.prototype.slice.call(document.querySelectorAll("[data-subject-card]"));
    var toggleAllBtn = document.querySelector("[data-toggle-all-cards]");

    function setCardExpanded(card, expanded) {
      var btn = card.querySelector("[data-card-toggle]");
      var body = card.querySelector("[data-card-body]");
      card.classList.toggle("is-collapsed", !expanded);
      if (btn) btn.setAttribute("aria-expanded", expanded ? "true" : "false");
      if (body) body.classList.toggle("is-collapsed", !expanded);
    }

    function syncToggleAllLabel() {
      if (!toggleAllBtn || cards.length === 0) return;
      var anyExpanded = cards.some(function (c) {
        return !c.classList.contains("is-collapsed");
      });
      toggleAllBtn.textContent = anyExpanded ? "Recolher tudo" : "Expandir tudo";
      toggleAllBtn.setAttribute("aria-pressed", anyExpanded ? "false" : "true");
    }

    cards.forEach(function (card) {
      var btn = card.querySelector("[data-card-toggle]");
      if (!btn) return;
      btn.addEventListener("click", function () {
        var expanded = btn.getAttribute("aria-expanded") === "true";
        setCardExpanded(card, !expanded);
        syncToggleAllLabel();
      });
    });

    if (toggleAllBtn) {
      toggleAllBtn.addEventListener("click", function () {
        var anyExpanded = cards.some(function (c) {
          return !c.classList.contains("is-collapsed");
        });
        var nextExpanded = !anyExpanded;
        cards.forEach(function (card) {
          setCardExpanded(card, nextExpanded);
        });
        syncToggleAllLabel();
      });
    }

    syncToggleAllLabel();
  }

  document.addEventListener("DOMContentLoaded", function () {
    initTheme();
    initMobileMenu();
    initGuideModal();
    initLoginForm();
    initRefreshForms();
    initDashboardViewAndFilters();
    initMobileCollapsibles();
  });
})();
