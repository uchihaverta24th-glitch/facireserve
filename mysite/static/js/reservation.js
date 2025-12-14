(function(){
  // Reservation stepper and equipment selection handler
  // Note: This file now handles delegated click events for data-action reserve-equipment
  // and the submitReservation final step. It uses CommonActions.openInputModal and
  // CommonActions.openActionModal instead of prompt/alert.
  const csrftoken = (function(){ const value = `; ${document.cookie}`; const parts = value.split(`; csrftoken=`); return (parts.length === 2) ? parts.pop().split(';').shift() : null; })();
  const apiAvailability = '/api/equipment/availability/';

  // Reservation state kept in-memory
  const reservationState = { reservationId: null, facilityId: null, start: null, end: null, notes: '', equipmentSelections: [] };

  function renderReview(){
    const rc = document.getElementById('reviewContent'); if(!rc) return;
    rc.innerHTML = `<div><b>Facility</b>: ${document.getElementById('facilitySelect').selectedOptions[0].text}</div><div><b>Start</b>: ${document.getElementById('startInput').value}</div><div><b>End</b>: ${document.getElementById('endInput').value}</div><div style="margin-top:12px;"><b>Equipment Selections</b>:</div>`;
    if(reservationState.equipmentSelections.length === 0){ rc.innerHTML += '<div>No equipment selected.</div>'; }
    else{ rc.innerHTML += '<ul>' + reservationState.equipmentSelections.map(e => `<li>${e.name} x${e.quantity}</li>`).join('') + '</ul>'; }
  }

  function openActionModal(title, message, onConfirm){
    if(window.CommonActions && window.CommonActions.openActionModal) return window.CommonActions.openActionModal(title, message, onConfirm);
    // fallback: call onConfirm without blocking (modal not present)
    try{ onConfirm(); } catch(e){}
  }

  function loadEquipmentLists(){
    if(!reservationState.start || !reservationState.end) return;
    fetch(`${apiAvailability}?start=${encodeURIComponent(reservationState.start)}&end=${encodeURIComponent(reservationState.end)}`)
      .then(r=>r.json()).then(data => {
        const avail = data.availability || {};
        const gsoList = Object.values(avail).filter(e => e.equipment_type === 'gso');
        const ccList = Object.values(avail).filter(e => e.equipment_type === 'computer_center');
        const gsoContainer = document.getElementById('gsoEquipmentList');
        const ccContainer = document.getElementById('ccEquipmentList');
        function renderList(list, container){
          container.innerHTML = '';
          list.forEach(item => {
            const div = document.createElement('div'); div.className = 'list-item';
            const sanitizedName = item.name.replace(/["'<>&]/g, '');
            div.innerHTML = `<div style="display:flex;justify-content:space-between;align-items:center;"><div><b>${item.name}</b> • Available: <span data-available-count="${item.id}">${item.available}</span></div><div><input type="number" min="0" max="${item.available}" value="0" data-eq-input-id="${item.id}" style="width:80px;"/></div></div><div style="margin-top:6px;"><button class="btn btn-ghost" data-action="add-equipment" data-eq-id="${item.id}" data-eq-name="${sanitizedName}" data-available="${item.available}">Add</button></div>`;
            container.appendChild(div);
          });
        }
        renderList(gsoList, gsoContainer);
        renderList(ccList, ccContainer);
      }).catch(()=>{});
  }

  function addEquipmentSelection(equipmentId, name, inputEl, available){
    const qty = parseInt(inputEl.value || 0);
    if(qty <= 0){ openActionModal('Invalid quantity', 'Please select a quantity greater than 0'); return; }
    if(qty > available){ openActionModal('Quantity exceeds available', `Suggested max: ${available}`, ()=>{ inputEl.value = available; }); return; }
    // call equipment_reserve endpoint
    fetch(`/equipment/${equipmentId}/reserve/`, {method: 'POST', headers: {'X-CSRFToken': csrftoken, 'Content-Type':'application/x-www-form-urlencoded'}, body: new URLSearchParams({reservation_id: reservationState.reservationId, quantity: qty})})
      .then(r=>r.json()).then(data => {
        if(data.error){ openActionModal('Error', data.error || data.message || 'Unable to reserve'); return; }
        // Save locally for review
        reservationState.equipmentSelections.push({equipment_id: equipmentId, name: name, quantity: qty});
        renderReview();
      });
  }

  // Stepper wiring
  const toStep2Btn = document.getElementById('toStep2'); if(toStep2Btn){
    toStep2Btn.addEventListener('click', () => {
      const facilityId = document.getElementById('facilitySelect').value; const start = document.getElementById('startInput').value; const end = document.getElementById('endInput').value;
      if(!facilityId || !start || !end){ openActionModal('Missing information', 'Please select a facility and start/end times.'); return; }
      reservationState.facilityId = facilityId; reservationState.start = new Date(start).toISOString(); reservationState.end = new Date(end).toISOString();
      // create reservation on server
      fetch('{% url "create_reservation" %}', {method: 'POST', headers: {'X-CSRFToken': csrftoken, 'Content-Type': 'application/x-www-form-urlencoded'}, body: new URLSearchParams({facility_id: facilityId, start: reservationState.start, end: reservationState.end})})
        .then(r => r.json()).then(data => {
          if(data.error){ openActionModal('Error', data.error); return; }
          reservationState.reservationId = data.reservation_id; loadEquipmentLists(); document.getElementById('step-1').style.display='none'; document.getElementById('step-2').style.display='block';
          // start periodic availability polling
          if(window._reservationAvailabilityPoll) clearInterval(window._reservationAvailabilityPoll);
          window._reservationAvailabilityPoll = setInterval(loadEquipmentLists, 15000);
        });
    });
  }
  const toStep3Btn = document.getElementById('toStep3'); if(toStep3Btn) toStep3Btn.addEventListener('click', ()=>{ document.getElementById('step-2').style.display='none'; document.getElementById('step-3').style.display='block'; renderReview();});
  document.getElementById('backToStep1')?.addEventListener('click', ()=>{document.getElementById('step-2').style.display='none'; document.getElementById('step-1').style.display='block'; if(window._reservationAvailabilityPoll) clearInterval(window._reservationAvailabilityPoll);});
  document.getElementById('backToStep2')?.addEventListener('click', ()=>{document.getElementById('step-3').style.display='none'; document.getElementById('step-2').style.display='block';});

  // Listen for delegated add-equipment clicks
  document.addEventListener('click', function(e){
    const el = e.target.closest('[data-action="add-equipment"]'); if(!el) return;
    const eqId = el.dataset.eqId; const name = el.dataset.eqName; const available = parseInt(el.dataset.available||0);
    const parent = el.closest('.list-item'); const input = parent && parent.querySelector('[data-eq-input-id="' + eqId + '"]');
    if(!input) return;
    addEquipmentSelection(eqId, name, input, available);
  });

  // Delegated reserve-equipment handler (equipment detail page)
  document.addEventListener('click', function(e){
    const el = e.target.closest('[data-action="reserve-equipment"]'); if(!el) return;
    const eqId = el.dataset.eqId; const qtyInput = document.getElementById('quantity'); const qty = parseInt(qtyInput && qtyInput.value || 1);
    const openInputModal = window.CommonActions && window.CommonActions.openInputModal ? window.CommonActions.openInputModal : function(t,html,onConfirm){ try{ onConfirm(); } catch(e){} };
    const openActionModal = window.CommonActions && window.CommonActions.openActionModal ? window.CommonActions.openActionModal : function(t,m,onConfirm){ try{ onConfirm(); } catch(e){} };
    openInputModal('Attach to Reservation', `<div style="display:flex;flex-direction:column;gap:8px;"><label>Reservation ID</label><input id="reserveReservationId" class="form-control"/></div>`, function(){
      const reservationId = document.getElementById('reserveReservationId')?.value;
      if(!reservationId){ openActionModal('Missing reservation ID','Please provide a reservation ID to attach this equipment to.'); return; }
      fetch(`/equipment/${eqId}/reserve/`, {method: 'POST', headers: {'X-CSRFToken': csrftoken, 'Content-Type':'application/x-www-form-urlencoded'}, body: new URLSearchParams({reservation_id: reservationId, quantity: qty})})
        .then(r=>r.json()).then(data => {
          if(data.ok){ openActionModal('Requested','Equipment requested; awaiting approval.'); }
          else if(data.suggested_max){ openActionModal('Quantity exceeds available', `Suggested max ${data.suggested_max}`); }
          else if(data.error){ openActionModal('Error', data.error || data.message || 'Unable to reserve'); }
        }).catch(()=> openActionModal('Network error','Unable to reach server.'));
    });
  });

  // Submit reservation (final step)
  const submitReservationBtn = document.getElementById('submitReservation');
  if(submitReservationBtn){
    submitReservationBtn.addEventListener('click', function(){
      const onConfirm = function(){ window.location.href = '/my-reservations/'; };
      if(!reservationState.reservationId){ openActionModal('No reservation created','Please complete steps and create a reservation before submitting.'); return; }
      openActionModal('Submit Reservation', 'Confirm and finish reservation?', onConfirm);
    });
  }

  // Expose for debugging
  window.ReservationUI = { loadEquipmentLists, addEquipmentSelection, renderReview, reservationState };

})();
