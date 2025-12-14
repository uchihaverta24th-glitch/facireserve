(function(){
  const getCookie = window.CommonActions?.getCookie || function(name){ const value = `; ${document.cookie}`; const parts = value.split(`; ${name}=`); if(parts.length === 2) return parts.pop().split(';').shift(); };
  const openDetailModal = window.CommonActions?.openDetailModal || function(t,m,onConfirm){ try{ onConfirm(); } catch(e){} };

  const updateBtn = document.getElementById('updateStatusBtn');
  if(updateBtn){
    updateBtn.addEventListener('click', function(){
      const status = document.getElementById('status').value;
      if(!status){ openDetailModal('Missing status','Please select a status before updating.', function(){}); return; }
      openDetailModal('Confirm Status Update', 'Update reservation status to ' + status + '?', function(){
        fetch(window.location.pathname, {method:'POST', headers: {'X-CSRFToken': getCookie('csrftoken'), 'Content-Type': 'application/x-www-form-urlencoded'}, body: new URLSearchParams({status: status})}).then(()=> window.location.href = '/reservations/');
      });
    });
  }
})();
