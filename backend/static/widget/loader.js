/*
 Embeddable widget loader.

 Usage on an existing website (paste this in the HTML where you want the widget):
 <script src="https://your-backend.example/static/widget/loader.js" data-backend="https://your-backend.example"></script>

 The loader creates a floating chat button and opens an iframe pointing to
 {data-backend}/static/widget/embed.html. Keep API keys server-side; do NOT
 include secrets in public pages.
*/
(function(){
  try{
    const currentScript = document.currentScript || (function(){
      const scripts=document.getElementsByTagName('script'); return scripts[scripts.length-1];
    })();
    const backend = (currentScript && currentScript.getAttribute('data-backend')) || location.origin;

    // create styles
    const style = document.createElement('style');
    style.textContent = `
      .la-widget-btn{position:fixed;right:20px;bottom:24px;width:56px;height:56px;border-radius:28px;background:#4f46e5;color:#fff;display:flex;align-items:center;justify-content:center;cursor:pointer;box-shadow:0 8px 30px rgba(2,6,23,0.12);z-index:100000}
      .la-widget-iframe{position:fixed;right:20px;bottom:92px;width:380px;height:540px;border-radius:12px;border:0;box-shadow:0 16px 50px rgba(2,6,23,0.16);z-index:100000}
      @media(max-width:520px){.la-widget-iframe{right:10px;left:10px;bottom:72px;width:auto;height:60vh;border-radius:12px}}
    `;
    document.head.appendChild(style);

    // button
    const btn = document.createElement('div'); btn.className='la-widget-btn'; btn.title='Chat with us'; btn.innerHTML = '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M21 15a2 2 0 0 1-2 2H8l-5 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v10z" fill="currentColor"></path></svg>';
    document.body.appendChild(btn);

    let iframe = null; let openFlag=false;

    function openWidget(){
      if(openFlag) return;
      iframe = document.createElement('iframe');
      iframe.className='la-widget-iframe';
      iframe.src = backend.replace(/\/$/,'') + '/static/widget/embed.html?origin=' + encodeURIComponent(location.origin);
      iframe.setAttribute('aria-hidden','false');
      iframe.setAttribute('title','Chat');
      document.body.appendChild(iframe);
      openFlag = true;
    }
    function closeWidget(){
      if(!openFlag) return;
      try{ iframe.remove(); }catch(e){}
      iframe=null; openFlag=false;
    }

    btn.addEventListener('click', ()=>{ if(openFlag) closeWidget(); else openWidget(); });

    // Close widget when page navigates or user clicks outside (optional)
    window.addEventListener('message', (ev)=>{
      // support messages from embed (like 'close')
      if(ev && ev.data && ev.data.type === 'la-widget-close') closeWidget();
    }, false);

  }catch(e){ console.warn('LA widget failed to initialize', e); }
})();
