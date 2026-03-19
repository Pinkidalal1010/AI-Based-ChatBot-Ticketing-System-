/* super_dashboard.js */

function filterTable() {
  const search   = document.getElementById('searchInput').value.toLowerCase();
  const status   = document.getElementById('statusFilter').value;
  const priority = document.getElementById('priorityFilter').value;
  const dept     = document.getElementById('deptFilter').value;

  const rows = document.querySelectorAll('#ticketsTable tbody tr');
  let count  = 0;

  rows.forEach(row => {
    const text        = row.textContent.toLowerCase();
    const rowStatus   = row.dataset.status;
    const rowPriority = row.dataset.priority;
    const rowDept     = row.dataset.dept;

    const matchSearch   = !search   || text.includes(search);
    const matchStatus   = !status   || rowStatus   === status;
    const matchPriority = !priority || rowPriority === priority;
    const matchDept     = !dept     || rowDept     === dept;

    const show = matchSearch && matchStatus && matchPriority && matchDept;
    row.style.display = show ? '' : 'none';
    if (show) count++;
  });

  document.getElementById('ticketCount').textContent = count + ' tickets';
}

async function updateStatus(ticketId, newStatus) {
  try {
    const res = await fetch('/api/update_ticket', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ticket_id: ticketId, status: newStatus })
    });
    if (res.ok) showToast('✅ Status updated!');
    else        showToast('⚠️ Update failed.', true);
  } catch (e) {
    showToast('⚠️ Network error.', true);
  }
}

function showToast(msg = '✅ Done!', isError = false) {
  const t = document.getElementById('toast');
  t.textContent = msg;
  t.style.background = isError ? '#ef4444' : '#10b981';
  t.classList.add('show');
  setTimeout(() => t.classList.remove('show'), 2500);
}