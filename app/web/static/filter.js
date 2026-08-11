/* 知识列表实时过滤：输入防抖 300ms，拉取 /knowledge/table 局部刷新。 */
(() => {
  const form = document.getElementById('filter-form');
  if (!form) return;

  const debounce = (fn, ms) => {
    let timer;
    return (...args) => {
      clearTimeout(timer);
      timer = setTimeout(() => fn(...args), ms);
    };
  };

  function refresh() {
    const params = new URLSearchParams(new FormData(form));
    fetch(`/knowledge/table?${params.toString()}`)
      .then((r) => r.text())
      .then((html) => {
        document.getElementById('table-container').innerHTML = html;
      })
      .catch(() => {});
  }

  form.addEventListener('input', debounce(refresh, 300));
  form.addEventListener('change', refresh);
})();
