// Common action utilities used across templates
(function(){
  function getCookie(name) { const value = `; ${document.cookie}`; const parts = value.split(`; ${name}=`); if (parts.length === 2) return parts.pop().split(';').shift(); }

  function openActionModal(title, message, onConfirm){
    let modal = document.getElementById('actionModal');
    if(!modal){
      modal = document.createElement('div');
      modal.id = 'actionModal'; modal.className = 'modal-wrapper'; modal.style.display='none';
      modal.innerHTML = `
        <div class="modal-dialog" role="dialog" aria-modal="true">\n            <div class="modal-header">\n                <h2 id="actionModalTitle">Action</h2>\n                <button class="modal-close" data-action="close-action-modal">✕</button>\n            </div>\n            <div class="modal-body">\n                <div id="actionModalBody"></div>\n                <div style="margin-top:12px;display:flex;gap:8px;justify-content:flex-end;">\n                    <button class="btn btn-ghost" data-action="close-action-modal">Cancel</button>\n                    <button class="btn btn-primary" id="actionConfirmBtn">Confirm</button>\n                </div>\n            </div>\n        </div>`;
      document.body.appendChild(modal);
    }
    document.getElementById('actionModalTitle').innerText = title;
    document.getElementById('actionModalBody').innerText = message;
    modal.style.display = 'flex';
    const confirmBtn = document.getElementById('actionConfirmBtn');
    // remove previous listeners
    const newBtn = confirmBtn.cloneNode(true);
    confirmBtn.parentNode.replaceChild(newBtn, confirmBtn);
    newBtn.addEventListener('click', function(){ try{ onConfirm(); } catch(e){}; closeActionModal(); });
  }
  function closeActionModal(){ ['actionModal','inputActionModal','detailActionModal'].forEach(id => { const modal = document.getElementById(id); if(modal) modal.style.display = 'none'; }); }
    function openDetailModal(title, message, onConfirm){
      let modal = document.getElementById('detailActionModal');
      if(!modal){
        modal = document.createElement('div'); modal.id = 'detailActionModal'; modal.className = 'modal-wrapper'; modal.style.display='none';
        modal.innerHTML = `\n        <div class="modal-dialog" role="dialog" aria-modal="true">\n            <div class="modal-header">\n                <h2 id="detailActionModalTitle">Action</h2>\n                <button class="modal-close" data-action="close-detail-modal">✕</button>\n            </div>\n            <div class="modal-body">\n                <div id="detailActionModalBody"></div>\n                <div style="margin-top:12px;display:flex;gap:8px;justify-content:flex-end;">\n                    <button class="btn btn-ghost" data-action="close-detail-modal">Cancel</button>\n                    <button class="btn btn-primary" id="detailActionConfirmBtn">Confirm</button>\n                </div>\n            </div>\n        </div>`;
        document.body.appendChild(modal);
      }
      document.getElementById('detailActionModalTitle').innerText = title;
      document.getElementById('detailActionModalBody').innerText = message;
      modal.style.display = 'flex';
      const confirmBtn = document.getElementById('detailActionConfirmBtn');
      const newBtn = confirmBtn.cloneNode(true);
      confirmBtn.parentNode.replaceChild(newBtn, confirmBtn);
      newBtn.addEventListener('click', function(){ try{ onConfirm(); } catch(e){}; closeDetailModal(); });
    }
    function closeDetailModal(){ const modal = document.getElementById('detailActionModal'); if(modal) modal.style.display = 'none'; }
    function openInputModal(title, htmlContent, onConfirm){
      let modal = document.getElementById('inputActionModal');
      if(!modal){
        modal = document.createElement('div'); modal.id = 'inputActionModal'; modal.className = 'modal-wrapper'; modal.style.display='none';
        modal.innerHTML = `\n        <div class="modal-dialog" role="dialog" aria-modal="true">\n            <div class="modal-header">\n                <h2 id="inputActionModalTitle">Action</h2>\n                <button class="modal-close" data-action="close-action-modal">✕</button>\n            </div>\n            <div class="modal-body">\n                <div id="inputActionModalBody"></div>\n                <div style="margin-top:12px;display:flex;gap:8px;justify-content:flex-end;">\n                    <button class="btn btn-ghost" data-action="close-action-modal">Cancel</button>\n                    <button class="btn btn-primary" id="inputActionConfirmBtn">Confirm</button>\n                </div>\n            </div>\n        </div>`;
        document.body.appendChild(modal);
      }
      document.getElementById('inputActionModalTitle').innerText = title;
      document.getElementById('inputActionModalBody').innerHTML = htmlContent;
      modal.style.display = 'flex';
      const confirmBtn = document.getElementById('inputActionConfirmBtn');
      const newBtn = confirmBtn.cloneNode(true);
      confirmBtn.parentNode.replaceChild(newBtn, confirmBtn);
      newBtn.addEventListener('click', function(){ try{ onConfirm(document.getElementById('inputActionModalBody')); } catch(e){}; closeActionModal(); });
    }

  // Close handler
  document.addEventListener('click', function(e){
    const target = e.target.closest('[data-action]');
    if(!target) return;
    const action = target.dataset.action;
    if(action === 'close-action-modal'){
      e.preventDefault(); closeActionModal();
    }
    if(action === 'close-detail-modal'){
      e.preventDefault(); closeDetailModal();
    }
  });
  // Generic UI actions: show/hide confirmation, reset/submit forms
  document.addEventListener('click', function(e){
    const target = e.target.closest('[data-action]'); if(!target) return;
    const action = target.dataset.action;
    if(action === 'reset-form'){
      const formId = target.dataset.target; const form = formId ? document.querySelector(formId) : target.closest('form'); if(form) form.reset();
    }
    if(action === 'show-confirmation'){
      const modalSelector = target.dataset.target || '#confirmationModal'; const modal = document.querySelector(modalSelector); if(modal) modal.classList.add('show');
    }
    if(action === 'hide-confirmation'){
      const modalSelector = target.dataset.target || '#confirmationModal'; const modal = document.querySelector(modalSelector); if(modal) modal.classList.remove('show');
    }
    if(action === 'submit-form'){
      const formId = target.dataset.target; const form = formId ? document.querySelector(formId) : target.closest('form'); if(form) form.submit();
    }
    if(action === 'show-section'){
      const section = target.dataset.target;
      if(!section) return;
      document.querySelectorAll('.settings-section').forEach(s => s.classList.remove('active'));
      const el = document.getElementById(section + '-section'); if(el) el.classList.add('active');
      document.querySelectorAll('.settings-menu .menu-item').forEach(m => m.classList.remove('active'));
      target.classList.add('active');
    }
    if(action === 'open-modal'){
      const sel = target.dataset.target; if(!sel) return; const el = document.querySelector(sel); if(el) el.classList.add('active');
    }
    if(action === 'close-modal'){
      const sel = target.dataset.target; if(!sel) return; const el = document.querySelector(sel); if(el) el.classList.remove('active');
    }
    if(action === 'open-login'){
      const el = document.getElementById('loginModal'); if(el) el.classList.add('active');
    }
    if(action === 'close-login'){
      const el = document.getElementById('loginModal'); if(el) el.classList.remove('active');
    }
    if(action === 'open-signup'){
      const el = document.getElementById('signupModal'); if(el) el.classList.add('active');
    }
    if(action === 'change-slide'){
      const dir = parseInt(target.dataset.direction||0);
      if(Number.isInteger(dir) && window.changeSlide) window.changeSlide(dir);
    }
    if(action === 'navigate'){
      const href = target.dataset.href; if(href) window.location.href = href;
    }
    if(action === 'close-signup'){
      const el = document.getElementById('signupModal'); if(el) el.classList.remove('active');
    }
    if(action === 'close-message'){
      const selector = target.dataset.target || '.message';
      const msg = target.closest(selector);
      if(msg){ msg.style.animation = 'slideUp 0.4s ease-in-out forwards'; setTimeout(()=> msg.remove(), 400); }
    }
  });

  // Expose globally
  window.CommonActions = {
    getCookie: getCookie,
    openActionModal: openActionModal,
    closeActionModal: closeActionModal,
    openDetailModal: openDetailModal,
    closeDetailModal: closeDetailModal,
    openInputModal: openInputModal,
  };

})();
