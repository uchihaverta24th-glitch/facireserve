(function(){
  // admin dashboard actions - relies on CommonActions
  const getCookie = window.CommonActions && window.CommonActions.getCookie ? window.CommonActions.getCookie : function(){return null;};
  const openActionModal = window.CommonActions && window.CommonActions.openActionModal ? window.CommonActions.openActionModal : function(t,m,onConfirm){ try{ onConfirm(); } catch(e){} };

  function postJson(url){
    return fetch(url, {method:'POST', headers: {'X-CSRFToken': getCookie('csrftoken'), 'Accept':'application/json'}}).then(r=>r.json().catch(()=>({}))).catch(()=>({}));
  }
  function postFormData(url, formData){
    return fetch(url, { method: 'POST', headers: { 'X-CSRFToken': getCookie('csrftoken') , 'Accept': 'application/json' }, body: formData }).then(r=>r.json().catch(()=>({}))).catch(()=>({}));
  }

  function handleApproveReservation(resId){
    openActionModal('Approve Reservation','Approve reservation ' + resId + '?', function(){ postJson(`/reservation/${resId}/approve-facility/`).then(()=> location.reload()); });
  }
  function handleRejectReservation(resId){
    openActionModal('Reject Reservation','Reject reservation ' + resId + '?', function(){ postJson(`/reservation/${resId}/reject-facility/`).then(()=> location.reload()); });
  }
  function handleCancelReservation(resId){
    openActionModal('Cancel Reservation','Cancel reservation ' + resId + '?', function(){ postJson(`/reservation/${resId}/cancel/`).then(()=> location.reload()); });
  }

  function handleSoftDeleteFacility(facId, name){
    openActionModal('Delete Facility','Delete facility "' + name + '"? This is a soft-delete and will be blocked if there are active reservations.', function(){
      postJson(`/facility/${facId}/soft-delete/`).then(data=>{ if(data.error){ openActionModal('Action Blocked', data.message || 'Unable to delete'); return; } location.reload(); });
    });
  }
  function handleSoftDeleteEquipment(eqId, name){
    openActionModal('Delete Equipment','Delete equipment "' + name + '"? This is a soft-delete and will be blocked if there are approved reservations.', function(){
      postJson(`/equipment/${eqId}/soft-delete/`).then(data=>{ if(data.error){ openActionModal('Action Blocked', data.message || 'Unable to delete'); return; } location.reload(); });
    });
  }

  function handleApproveEquipment(erId, name){
    openActionModal('Approve Equipment','Approve equipment "' + name + '" request?', function(){ postJson(`/equipment-reservation/${erId}/approve/`).then(()=> location.reload()); });
  }
  function handleRejectEquipment(erId, name){
    openActionModal('Reject Equipment','Reject equipment "' + name + '" request?', function(){ postJson(`/equipment-reservation/${erId}/reject/`).then(()=> location.reload()); });
  }
  function handleClearEquipment(erId, name){
    openActionModal('Clear Equipment','Mark equipment "' + name + '" as cleared?', function(){ postJson(`/equipment-reservation/${erId}/clear/`).then(data=>{ if(data.ok){ location.reload(); } else { openActionModal('Error', data.error || 'Unable to clear equipment'); } }); });
  }

  function handleApproveReservationFacility(resId, facId){
    openActionModal('Approve Facility','Approve this facility for reservation ' + resId + '?', function(){ const fd = new FormData(); fd.append('facility_id', facId); postFormData(`/reservation/${resId}/approve-facility/`, fd).then(()=> location.reload()); });
  }

  function handleRejectReservationFacility(resId, facId){
    openActionModal('Reject Facility','Reject this facility for reservation ' + resId + '?', function(){ const fd = new FormData(); fd.append('facility_id', facId); postFormData(`/reservation/${resId}/reject-facility/`, fd).then(()=> location.reload()); });
  }

  function handleOpenAddFacility(){
    console.log('admin-actions: open-add-facility handler invoked');
    const html = `
      <form id="createFacilityForm" enctype="multipart/form-data">
        <div style="display:flex;flex-direction:column;gap:8px;">
          <label>Name</label>
          <input required id="fac_name" name="name" type="text" />
          <label>Description</label>
          <textarea required id="fac_description" name="description"></textarea>
          <label>Capacity</label>
          <input required id="fac_capacity" name="capacity" type="number" min="1" value="50" />
          <label>Facility Type</label>
          <select required id="fac_type" name="type">` + window.ADMIN_FACILITY_TYPES_HTML + `</select>
          <label>Image</label>
          <input required id="fac_image" name="image" type="file" accept="image/*" />
          <label><input id="fac_is_active" name="is_active" type="checkbox" checked="checked" /> Active</label>
        </div>
      </form>`;
    // Use input modal to show HTML content
    window.CommonActions.openInputModal('Create Facility', html, function(body){
      console.log('admin-actions: openInputModal callback');
      const form = document.getElementById('createFacilityForm');
      const fd = new FormData(form);
      postFormData('/facilities/create/', fd).then(data => {
        if(data.error){ openActionModal('Error', data.message || 'Unable to create facility'); return; }
        // Close and refresh page to reflect new facility
        location.reload();
      });
    });
  }

  document.addEventListener('click', function(e){
    const el = e.target.closest('[data-action]'); if(!el) return;
    const action = el.dataset.action;
    if(action === 'approve-reservation') return handleApproveReservation(el.dataset.resId);
    if(action === 'reject-reservation') return handleRejectReservation(el.dataset.resId);
    if(action === 'approve-reservation-facility') return handleApproveReservationFacility(el.dataset.resId, el.dataset.facId);
    if(action === 'reject-reservation-facility') return handleRejectReservationFacility(el.dataset.resId, el.dataset.facId);
    if(action === 'cancel-reservation') return handleCancelReservation(el.dataset.resId);
    if(action === 'soft-delete-facility') return handleSoftDeleteFacility(el.dataset.facId, el.dataset.facName);
    if(action === 'soft-delete-equipment') return handleSoftDeleteEquipment(el.dataset.eqId, el.dataset.eqName);
    if(action === 'approve-equipment') return handleApproveEquipment(el.dataset.erId, el.dataset.eqName);
    if(action === 'reject-equipment') return handleRejectEquipment(el.dataset.erId, el.dataset.eqName);
    if(action === 'clear-equipment') return handleClearEquipment(el.dataset.erId, el.dataset.eqName);
    if(action === 'open-add-facility') return handleOpenAddFacility();
  });
})();
