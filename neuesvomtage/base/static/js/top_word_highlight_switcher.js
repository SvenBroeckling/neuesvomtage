(function () {
  var storageKey = 'highlight-top-words';

  function isEnabled() {
    try {
      return localStorage.getItem(storageKey) !== 'false';
    } catch (e) {
      return false;
    }
  }

  function setEnabled(enabled) {
    document.documentElement.classList.toggle('highlight-top-words', enabled);
    document.body.classList.toggle('highlight-top-words', enabled);
    var button = document.getElementById('top-word-highlight-toggle');
    if (button) {
      button.setAttribute('aria-pressed', String(enabled));
    }
  }

  document.addEventListener('DOMContentLoaded', function () {
    setEnabled(isEnabled());
    document.getElementById('top-word-highlight-toggle').addEventListener('click', function () {
      var enabled = !document.documentElement.classList.contains('highlight-top-words');
      try {
        localStorage.setItem(storageKey, String(enabled));
      } catch (e) { /* ignore */ }
      setEnabled(enabled);
    });
  });
})();
