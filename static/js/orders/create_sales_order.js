
const U = {
  str(v, fb = 'N/A') {
    return (v !== null && v !== undefined && String(v).trim() !== '') ? String(v) : fb;
  },
  num(v, fb = 0) {
    const n = parseFloat(v);
    return isNaN(n) ? fb : n;
  },
  cur(v) {
    return '₱ ' + U.num(v).toLocaleString('en-PH', {
      minimumFractionDigits: 2, maximumFractionDigits: 2,
    });
  },

  esc(s) {
    return String(s ?? '').replace(/[&<>"']/g, c =>
      ({ '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;' }[c])
    );
  },
};


const CustomerModal = (() => {
  let _dt, _bs, _ready = false;

  function _lazyInit() {
    if (_ready) return;
    _ready = true;

    _dt = $('#dtCust').DataTable({
      pageLength: 15,
      searching:  true,
      ordering:   true,
      dom: 't<"d-flex justify-content-between px-3 py-2"ip>',
      language: {
        emptyTable:  _noData('people',  'No customers loaded'),
        zeroRecords: _noData('search',  'No customers match'),
        info: '_START_–_END_ of _TOTAL_',
        paginate: { previous: '‹', next: '›' },
      },
    });


    $('#dtCustBody').on('click', 'tr', function () {
      const $r = $(this);
      _populate({
        CardCode:   $r.data('code'),
        CardName:   $r.data('name'),
        Address:    $r.data('addr'),
        LicTradNum: $r.data('tin'),
        Phone1:     $r.data('phone'),
        Balance:    $r.data('balance')
      });
      _bs.hide();
    });

    let _t;
    $('#custQ').on('input', function () {
      clearTimeout(_t);
      _t = setTimeout(() => { _dt.search($(this).val()).draw(); _info(); }, 280);
    }).on('keydown', e => {
      if (e.key === 'Enter') { e.preventDefault(); _dt.search($('#custQ').val()).draw(); }
    });

    $('#btnCustSrch').on('click', () => {
      const q = $('#custQ').val().trim();
      _dt.search(q).draw();
      _info();
    });

    document.getElementById('modalCust')
      .addEventListener('shown.bs.modal', () => { $('#custQ').focus(); _info(); });
  }


  function _populate(c) {
    $('#fCode').val(U.str(c.CardCode,   ''));
    $('#fName').val(U.str(c.CardName,   ''));
    $('#fAddr').val(U.str(c.Address,    ''));
    $('#fTin').val( U.str(c.LicTradNum, ''));
    $('#fPhone').val(U.str(c.Phone1,    ''));
    $('#fBalance').val(U.str(c.Balance, ''));
    $('#fSalesPerson').val(U.str(c.SalesPerson, ''));

    $('#custBadge').fadeIn(200);
    $('#fCode').addClass('border-success');
    setTimeout(() => $('#fCode').removeClass('border-success'), 1600);
    toast(`<b>${U.esc(c.CardName || c.CardCode || 'Customer')}</b> selected`, 'success');
  }


  function loadFromServer(q = '') {
    $.get(`/api/customers?q=${encodeURIComponent(q)}&top=200`, res => {
      _dt.clear();
      (res.data || []).forEach(c => {
        _dt.row.add(
          $(`<tr
              data-code="${U.esc(c.CardCode)}"
              data-name="${U.esc(c.CardName)}"
              data-addr="${U.esc(c.Address)}"
              data-tin="${U.esc(c.FederalTaxID)}"
              data-phone="${U.esc(c.Phone1)}"
              data-balance="${U.esc(c.CurrentAccountBalance || '')}"
              data-salesperson="${U.esc(c.salesEmployeeDetails?.SalesEmployeeName || '')}"
              >
            <td><span class="cp cp-b">${U.esc(c.CardCode || '—')}</span></td>
            <td class="fw-medium">${U.esc(c.CardName || 'N/A')}</td>
            <td class="text-muted" style="font-size:12px;">${U.esc(c.Address || 'N/A')}</td>
            <td class="text-muted font-monospace" style="font-size:11px;">${U.esc(c.FederalTaxID || 'N/A')}</td>
            <td class="text-muted" style="font-size:12px;">${U.esc(c.Phone1 || '—')}</td>
            <td class="text-end pe-3" style="font-size:12px;">${U.cur(c.CurrentAccountBalance)}</td>
          </tr>`)[0]
        );
      });
      _dt.draw();
      _info();
    }).fail(() => toast('Failed to load customers.', 'danger'));
  }

  function _info() {
    if (!_dt) return;
    const i = _dt.page.info();
    $('#custInfo').text(`${i.recordsDisplay} of ${i.recordsTotal} customer(s)`);
  }

  return {
    init() { _bs = bootstrap.Modal.getOrCreateInstance(document.getElementById('modalCust')); },
    open()  { _lazyInit(); _bs.show(); },
    loadFromServer,
  };
})();

const ItemModal = (() => {
  let _dt, _bs, _ready = false, _tk = null;

  function _lazyInit() {
    if (_ready) return;
    _ready = true;

    _dt = $('#dtItem').DataTable({
      pageLength: 15, searching: true, ordering: true,
      dom: 't<"d-flex justify-content-between px-3 py-2"ip>',
      language: {
        emptyTable:  _noData('boxes',   'No items loaded'),
        zeroRecords: _noData('search',  'No items match'),
        info: '_START_–_END_ of _TOTAL_',
        paginate: { previous: '‹', next: '›' },
      },
    });


    $('#dtItemBody').on('click', 'tr', function () {
      const $r = $(this);
      const item = {
        ItemCode:        U.str($r.data('code')),
        ItemDescription: U.str($r.data('name')),
        Price:           U.num($r.data('price')),
        UomCode:         U.str($r.data('uom'), 'PCS'),
        WarehouseCode:   U.str($r.data('wh'), ''),
        Quantity:        1,
      };
      if (_tk !== null) {
        LineManager.fillRow(_tk, item);
      } else {
        LineManager.addRow(item);
      }
      _bs.hide();
      _tk = null;
    });

    let _t;
    $('#itemQ').on('input', function () {
      clearTimeout(_t);
      _t = setTimeout(() => { _dt.search($(this).val()).draw(); _info(); }, 280);
    }).on('keydown', e => {
      if (e.key === 'Enter') { e.preventDefault(); _dt.search($('#itemQ').val()).draw(); }
    });
    $('#btnItemSrch').on('click', () => {
      const q = $('#itemQ').val().trim();
      _dt.search(q).draw();
      _info();
    });
    document.getElementById('modalItem')
      .addEventListener('shown.bs.modal', () => { $('#itemQ').focus(); _info(); });
  }

  function loadFromServer(q = '') {
    $.get(`/api/items?q=${encodeURIComponent(q)}&top=200`, res => {
      _dt.clear();
      (res.data || []).forEach(i => {
        const s = Math.floor(i.QuantityOnStock || 0);
        _dt.row.add(
          $(`<tr
              data-code="${U.esc(i.ItemCode)}"
              data-name="${U.esc(i.ItemName)}"
              data-price="${i.OnHand}"
              data-uom="${U.esc(i.BuyUnitMsr || 'PCS')}"
              data-wh="${U.esc(i.DfltWH || '')}"
              data-stock="${s}">
            <td><span class="cp cp-g">${U.esc(i.ItemCode || '—')}</span></td>
            <td class="fw-medium">${U.esc(i.ItemName || 'N/A')}</td>
            <td class="text-end pe-2">${U.cur(i.OnHand)}</td>
            <td class="text-center text-muted">${U.esc(i.BuyUnitMsr || 'PCS')}</td>
            <td class="text-end pe-2">
              <span class="badge border ${s>0?'stock-ok':'stock-zero'}"
                    style="font-size:11px;">${s}</span>
            </td>
            <td class="text-center">
              <span class="badge bg-secondary-subtle text-secondary border"
                    style="font-size:11px;">${U.esc(i.DefaultWarehouse || '—')}</span>
            </td>
          </tr>`)[0]
        );
      });
      _dt.draw();
      _info();
    }).fail(() => toast('Failed to load items.', 'danger'));
  }

  function _info() {
    if (!_dt) return;
    const i = _dt.page.info();
    $('#itemInfo').text(`${i.recordsDisplay} item(s)`);
  }

  return {
    init() { _bs = bootstrap.Modal.getOrCreateInstance(document.getElementById('modalItem')); },
    open(targetKey = null) { _tk = targetKey; _lazyInit(); _bs.show(); },
    loadFromServer,
  };
})();



const LineManager = (() => {
  let _key = window._KEY
  let DEFAULT_WH = window.DEFAULT_WH

  function addRow(item = {}) {
    let k     = _key++;
    const code  = U.str(item.ItemCode,        '');
    const desc  = U.str(item.ItemDescription, '');
    const qty   = U.num(item.Quantity,  1);
    const price = U.num(item.Price,     0);
    const uom   = U.str(item.UomCode,   'PCS');
    const wh    = U.str(item.WarehouseCode, DEFAULT_WH);

    const $tr = $(`
      <tr class="so-ln" data-key="${k}">
        <td class="text-muted rn"></td>
        <td>
          <div class="input-group input-group-sm">
            <input type="text" name="ItemCode[]"
                   class="form-control font-monospace l-code"
                   value="${U.esc(code)}" placeholder="Code" required>
            <button type="button"
                    class="btn btn-outline-secondary py-0 px-2 btn-row-srch"
                    data-key="${k}" title="Search item">
              <i class="bi bi-search" style="font-size:11px;"></i>
            </button>
          </div>
        </td>
        <td>
          <input type="text" name="ItemDescription[]"
                 class="form-control form-control-sm l-desc"
                 value="${U.esc(desc)}" placeholder="Description">
        </td>
        <td>
          <input type="number" name="Quantity[]"
                 class="form-control form-control-sm text-end l-qty"
                 value="${qty}" min="0.0001" step="0.0001" required>
        </td>
        <td>
          <input type="text" name="UomCode[]"
                 class="form-control form-control-sm text-center l-uom"
                 value="${U.esc(uom)}" style="width:52px;">
        </td>
        <td>
          <input type="number" name="UnitPrice[]"
                 class="form-control form-control-sm text-end l-price"
                 value="${price.toFixed(2)}" min="0" step="0.01">
        </td>
        <td>
          <input type="text" name="WarehouseCode[]"
                 class="form-control form-control-sm text-center l-wh"
                 value="${U.esc(wh)}" style="width:60px;">
        </td>
        <td class="text-end l-total fw-semibold text-primary">
          ${U.cur(qty * price)}
        </td>
        <td>
          <button type="button" class="btn-rm btn-row-rm" data-key="${k}">
            <i class="bi bi-x-circle-fill"></i>
          </button>
        </td>
      </tr>
    `);

    $tr.on('input', '.l-qty, .l-price', () => _recalcRow($tr));

    $tr.on('blur', '.l-code', async function () {
      const code = $(this).val().trim();
      if (!code) return;
      try {
        const res = await $.getJSON(`/api/items/${encodeURIComponent(code)}`);
        if (res.ItemCode) {
          $tr.find('.l-desc').val(U.str(res.ItemName));
          $tr.find('.l-price').val(U.num(res.SalesPrice).toFixed(2));
          $tr.find('.l-uom').val(res.SalesUnit || 'PCS');
          $tr.find('.l-wh').val(res.DefaultWarehouse || DEFAULT_WH);
          _recalcRow($tr);
        }
      } catch (_) {}
    });

    $tr.on('click', '.btn-row-srch', function () {
      ItemModal.open(parseInt($(this).data('key')));
    });

    $tr.on('click', '.btn-row-rm', () => {
      $tr.fadeOut(140, () => { $tr.remove(); _syncUI(); recalcAll(); });
    });

    $('#linesBody').append($tr);
    _syncUI();
    _recalcRow($tr);
    return k;
  }

  function fillRow(key, item) {
    const $tr = $(`#linesBody tr[data-key="${key}"]`);
    if (!$tr.length) { addRow(item); return; }
    if (item.ItemCode)        $tr.find('.l-code').val(item.ItemCode);
    if (item.ItemDescription) $tr.find('.l-desc').val(item.ItemDescription);
    if (item.Price  != null)  $tr.find('.l-price').val(U.num(item.Price).toFixed(2));
    if (item.UomCode)         $tr.find('.l-uom').val(item.UomCode);
    if (item.WarehouseCode)   $tr.find('.l-wh').val(item.WarehouseCode);
    _recalcRow($tr);
  }

  function _recalcRow($tr) {
    const total = U.num($tr.find('.l-qty').val()) * U.num($tr.find('.l-price').val());
    $tr.find('.l-total').text(U.cur(total));
    recalcAll();
  }

  function recalcAll() {
    let sum = 0;
    $('#linesBody tr.so-ln').each(function () {
      sum += U.num($(this).find('.l-qty').val()) * U.num($(this).find('.l-price').val());
    });
    const vat = sum * 0.12;
    $('#ftTotal, #sumSub').text(U.cur(sum));
    $('#sumTotal').text(U.cur(sum));
    $('#sumVat').text(U.cur(vat));
  }

  function _syncUI() {
    const n  = $('#linesBody tr.so-ln').length;
    const pl = n === 1 ? 'item' : 'items';
    $('#linesEmpty').toggle(n === 0);
    $('#linesWrap').toggle(n > 0);
    $('#lineCnt').text(`${n} ${pl}`);
    $('#ftCnt').text(`${n} ${pl} · `);
    $('#sumCnt').text(n);
    $('#linesBody tr.so-ln').each((i, el) => $(el).find('.rn').text(i + 1));
  }

  return { addRow, fillRow, recalcAll };
})();


$('#soForm').on('submit', async function (e) {
  e.preventDefault();

  if (!$('#fCode').val().trim()) {
    toast('Please select a customer first.', 'danger');
    CustomerModal.open();
    return;
  }
  if (!$('#linesBody tr.so-ln').length) {
    toast('Please add at least one item line.', 'danger');
    return;
  }
  if (!this.checkValidity()) {
    this.classList.add('was-validated');
    return;
  }

  const lines = [];
  $('#linesBody tr.so-ln').each(function () {
    lines.push({
      ItemCode:        $(this).find('[name="ItemCode[]"]').val().trim(),
      ItemDescription: $(this).find('[name="ItemDescription[]"]').val().trim(),
      Quantity:        parseFloat($(this).find('[name="Quantity[]"]').val())   || 1,
      UnitPrice:       parseFloat($(this).find('[name="UnitPrice[]"]').val())  || 0,
      WarehouseCode:   $(this).find('[name="WarehouseCode[]"]').val().trim(),
      UomCode:         $(this).find('[name="UomCode[]"]').val().trim(),
    });
  });

  // FIX-3: Parse SalesPersonCode to integer — SAP rejects a string value for this field.
  const spRaw = $('[name=SalesPersonCode]').val().trim();
  const spCode = spRaw ? parseInt(spRaw, 10) : undefined;

  const payload = {
    CardCode:      $('#fCode').val().trim(),
    CardName:      $('#fName').val().trim(),
    DocDate:       $('[name=DocDate]').val(),
    DocDueDate:    $('[name=DocDueDate]').val(),
    Comments:      $('[name=Comments]').val().trim(),
    DocumentLines: lines,
  };

  // Only include SalesPersonCode if we have a valid integer
  if (spCode && !isNaN(spCode)) {
    payload.SalesPersonCode = spCode;
  }

  const $btn = $('#btnSubmit').prop('disabled', true)
    .html('<span class="spinner-border spinner-border-sm me-2"></span>Creating…');

  try {
    const res  = await fetch('/api/orders', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const data = await res.json();

    if (!res.ok) {
      toast(data.error || 'SAP returned an error.', 'danger');
      $btn.prop('disabled', false).html('<i class="bi bi-check-circle-fill me-1"></i>Create Sales Order');
      return;
    }

    toast(`Sales Order #${data.DocNum || data.DocEntry} created! Sent for approval.`, 'success');
    // FIX-1: Was /sales/orders/${data.DocEntry} — wrong prefix, routes are at /orders/{id}
    setTimeout(() => { window.location.href = `/orders/${data.DocEntry}`; }, 1200);
  } catch (err) {
    toast('Network error. Please try again.', 'danger');
    $btn.prop('disabled', false).html('<i class="bi bi-check-circle-fill me-1"></i>Create Sales Order');
  }
});


function toast(msg, type = 'info') {
  const cfg = {
    success: { icon:'check-circle-fill', bg:'#f0fdf4', bdr:'#86efac', txt:'#15803d' },
    danger:  { icon:'x-octagon-fill',    bg:'#fff1f2', bdr:'#fca5a5', txt:'#dc2626' },
    info:    { icon:'info-circle-fill',  bg:'#eff6ff', bdr:'#93c5fd', txt:'#1d4ed8' },
  }[type] || { icon:'info-circle-fill', bg:'#f8fafc', bdr:'#cbd5e1', txt:'#475569' };

  const $t = $(`
    <div class="so-toast"
         style="background:${cfg.bg};border:1px solid ${cfg.bdr};border-left:3px solid ${cfg.txt};">
      <i class="bi bi-${cfg.icon}" style="color:${cfg.txt};font-size:15px;flex-shrink:0;"></i>
      <span style="font-size:13px;color:#1e293b;">${msg}</span>
      <button type="button" class="btn-close ms-auto" style="font-size:11px;"
              onclick="$(this).parent().fadeOut(200,()=>$(this).parent().remove())"></button>
    </div>`
  ).appendTo('#toastRack');
  setTimeout(() => $t.fadeOut(400, () => $t.remove()), 5000);
}

function _noData(icon, msg) {
  return `<div class="text-center py-4 text-muted">
    <i class="bi bi-${icon} d-block" style="font-size:28px;opacity:.18;margin-bottom:8px;"></i>
    <span style="font-size:13px;">${msg}</span></div>`;
}


$(function () {
  CustomerModal.init();
  ItemModal.init();

  // Default today's date
  if (!$('#fDocDate').val()) {
    $('#fDocDate').val(new Date().toISOString().split('T')[0]);
  }

  // Wire main buttons
  $('#btnSearchCust').on('click', () => CustomerModal.open());
  $('#btnAddItem').on('click',    () => ItemModal.open());

  if (window._IsNotEmptyFormLines > 0) {
    (function () {
      const n = $('#linesBody tr.so-ln').length;
      if (!n) return;
      $('#linesEmpty').hide();
      $('#linesWrap').show();
      const pl = n === 1 ? 'item' : 'items';
      $('#lineCnt').text(`${n} ${pl}`);
      $('#ftCnt').text(`${n} ${pl} · `);
      $('#sumCnt').text(n);
      $('#linesBody tr.so-ln').each((i, el) => $(el).find('.rn').text(i + 1));

      // Bind events to pre-rendered rows
      $('#linesBody tr.so-ln').each(function () {
        const $tr = $(this);
        $tr.on('input', '.l-qty, .l-price', function () {
          const t = (parseFloat($tr.find('.l-qty').val())   || 0)
                  * (parseFloat($tr.find('.l-price').val()) || 0);
          $tr.find('.l-total').text(U.cur(t));
          LineManager.recalcAll();
        });
        $tr.on('click', '.btn-row-srch', function () {
          ItemModal.open(parseInt($(this).data('key')));
        });
        $tr.on('click', '.btn-row-rm', () => {
          $tr.fadeOut(140, () => { $tr.remove(); LineManager.recalcAll(); });
        });
      });
      LineManager.recalcAll();
    })();
  }
});