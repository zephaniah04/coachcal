/* Android app glue — loaded only in the app build (app/www) */
(function () {
  const cap = window.Capacitor;
  const plugins = (cap && cap.Plugins) || {};

  // In-app back arrow
  document.querySelectorAll('.app-back').forEach((b) => {
    b.addEventListener('click', () => {
      if (history.length > 1) history.back();
      else window.location.href = b.closest('.app-bar').querySelector('.app-logo').getAttribute('href');
    });
  });

  // Hardware / gesture back: go back a page, or close the app from the home screen
  if (plugins.App) {
    plugins.App.addListener('backButton', ({ canGoBack }) => {
      if (document.body.classList.contains('menu-open')) return;
      if (canGoBack && !document.body.classList.contains('home')) history.back();
      else plugins.App.exitApp();
    });
  }

  // Light status-bar icons on the navy app bar
  if (plugins.SystemBars && plugins.SystemBars.setStyle) {
    plugins.SystemBars.setStyle({ style: 'DARK' }).catch(() => {});
  }

  // Hide the splash once the first page has painted
  if (plugins.SplashScreen) {
    window.addEventListener('load', () => plugins.SplashScreen.hide().catch(() => {}));
  }

  // Keep the active tab from reloading the same page on tap: scroll to top instead
  document.querySelectorAll('.tab.is-on').forEach((t) => {
    t.addEventListener('click', (ev) => { ev.preventDefault(); window.scrollTo({ top: 0, behavior: 'smooth' }); });
  });
})();
