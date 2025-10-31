//const baseURL = "http://localhost:8000";
const baseURL = `${window.location.protocol}//${window.location.hostname}:8000`;


document.addEventListener("DOMContentLoaded", () => {
  loadShops();
  document.getElementById("reloadShops").addEventListener("click", loadShops);
  document.getElementById("shopSelect").addEventListener("change", handleShopSelect);
  document.getElementById("searchForm").addEventListener("submit", handleSearch);
  document.getElementById("themeToggle").addEventListener("click", toggleTheme);
  restoreTheme();
});

function toggleTheme() {
  const body = document.body;
  const btn = document.getElementById("themeToggle");
  const isDark = body.classList.toggle("dark");
  btn.textContent = isDark ? "☀️" : "🌙";
  localStorage.setItem("theme", isDark ? "dark" : "light");
}

function restoreTheme() {
  const mode = localStorage.getItem("theme");
  if (mode === "dark") {
    document.body.classList.add("dark");
    document.getElementById("themeToggle").textContent = "☀️";
  }
}

async function loadShops() {
  const select = document.getElementById("shopSelect");
  select.innerHTML = `<option value="">読み込み中...</option>`;
  try {
    const res = await fetch(`${baseURL}/shops`);
    const data = await res.json();
    select.innerHTML = `<option value="">-- ショップを選択 --</option>`;
    if (Array.isArray(data)) {
      data.forEach(shop => {
        const option = document.createElement("option");
        option.value = shop.id;
        option.textContent = `${shop.name}`;
        select.appendChild(option);
      });
    } else {
      select.innerHTML = `<option value="">ショップが見つかりません</option>`;
    }
  } catch (e) {
    select.innerHTML = `<option value="">読み込みエラー: ${e}</option>`;
  }
}

async function handleShopSelect() {
  const shopId = this.value;
  const area = document.getElementById("resultArea");
  if (!shopId) {
    area.innerHTML = "";
    return;
  }
  area.innerHTML = '<div class="text-center my-3 text-muted">読み込み中...</div>';
  try {
    const res = await fetch(`${baseURL}/shops/${shopId}/items`);
    const data = await res.json();
    renderResults(data.items || []);
  } catch (err) {
    area.innerHTML = `<div class="alert alert-danger">エラー: ${err}</div>`;
  }
}

async function handleSearch(e) {
  e.preventDefault();
  const params = new URLSearchParams();
  const tagVal = document.getElementById("tag").value.trim();
  if (tagVal) tagVal.split(",").forEach(t => params.append("tag", t.trim()));
  const shopName = document.getElementById("shop_name").value.trim();
  if (shopName) params.append("shop_name", shopName);
  const fileName = document.getElementById("file_name").value.trim();
  if (fileName) params.append("file_name", fileName);
  const downloaded = document.getElementById("downloaded").value;
  if (downloaded) params.append("downloaded", downloaded);

  const area = document.getElementById("resultArea");
  area.innerHTML = '<div class="text-center my-3 text-muted">検索中...</div>';

  try {
    const res = await fetch(`${baseURL}/items/search?${params}`);
    const data = await res.json();
    renderResults(data);
  } catch (err) {
    area.innerHTML = `<div class="alert alert-danger">エラー: ${err}</div>`;
  }
}

function renderResults(items) {


  const area = document.getElementById("resultArea");
  area.innerHTML = "";
  if (!Array.isArray(items) || items.length === 0) {
    area.innerHTML = `<div class="alert alert-info">該当するアイテムが見つかりません。</div>`;
    return;
  }

  const grouped = {};
  items.forEach(i => {
    if (!grouped[i.name]) {
        grouped[i.name] = { ...i, variants: [] };
    }

    console.log(i.variants)
      if ('variants' in i) {

          for (const ii of i.variants) {
              console.log(ii)
              grouped[i.name].variants.push({
                  file_name: ii.file_name,
                  download_link: ii.download_link,
                  downloaded: ii.downloaded
             });
          }
      } else {
        grouped[i.name].variants.push({
          file_name: i.file_name,
          download_link: i.download_link,
          downloaded: i.downloaded
        });
      }
  });

  // ✅ カードをグリッド配置
  const row = document.createElement("div");
  row.className = "row g-4"; // Bootstrap spacing

  Object.values(grouped).forEach(i => {
    const col = document.createElement("div");
    col.className = "col-12 col-md-6 col-lg-4"; // ✅ 最大3列対応

    const card = document.createElement("div");
    card.className = "glass-card h-100 p-3";

    card.innerHTML = `
      <div class="mb-2 text-center">
        <img src="${i.image || "https://via.placeholder.com/300x200"}"
             class="item-img mb-2 rounded" alt="image"/>
        <h5><a href="${i.item_link || "#"}" target="_blank">${i.name}</a></h5>
      </div>
      <div class="tag-container mb-3">
        ${(i.tags || []).map(t => `<span class="tag" data-tag="${t}">${t}</span>`).join("")}
      </div>
      <div class="variant-list">
        ${i.variants.map(v => `
          <div class="variant-item">
            <span class="variant-name">${v.file_name || "-"}</span>
            <div class="variant-actions">
            ${(() => {
                
                // console.log(v)
  return v.downloaded ? "✅" : "❌";
})()}
              ${v.download_link ? `<a href="${v.download_link}" target="_blank" class="btn btn-sm btn-outline-success">DL</a>` : ""}
              ${v.downloaded ? "✅" : "❌"}
            </div>
          </div>`).join("")}
      </div>
    `;
    col.appendChild(card);
    row.appendChild(col);
  });

  area.appendChild(row);

  // タグクリックで検索
  document.querySelectorAll(".tag").forEach(tag =>
    tag.addEventListener("click", e => {
      document.getElementById("tag").value = e.target.dataset.tag;
      document.getElementById("searchForm").dispatchEvent(new Event("submit"));
    })
  );
}

