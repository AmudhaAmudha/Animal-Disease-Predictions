// Main client behavior: submit predict form, draw chart, update UI

document.addEventListener('DOMContentLoaded', function(){
  const form = document.getElementById('predictForm');
  const resDiv = document.getElementById('predictResult');
  const activityList = document.getElementById('activityList');

  form && form.addEventListener('submit', async (e)=>{
    e.preventDefault();
    const fd = new FormData(form);
    const payload = {};
    fd.forEach((v,k)=> payload[k] = v);

    resDiv.innerHTML = 'Predicting...';
    try{
      const r = await fetch('/api/predict', {
        method: 'POST',
        headers:{'Content-Type':'application/json'},
        body: JSON.stringify(payload)
      });
      if(r.status===401){
        window.location.href = '/login';
        return;
      }
      const data = await r.json();
      resDiv.innerHTML = `<strong>Risk:</strong> ${data.risk} &nbsp; <strong>Prob:</strong> ${data.probability} &nbsp; <em>score:</em> ${data.score}`;
      addActivity(`Prediction — Risk: ${data.risk} (prob ${data.probability})`);
      pushToChart(data);
    }catch(err){
      console.error(err);
      resDiv.innerHTML = '<span class="error">Could not reach server</span>';
    }
  });

  function addActivity(text){
    const el = document.createElement('div');
    el.className = 'activity-item';
    el.style.padding = '8px 6px';
    el.style.borderBottom = '1px dashed rgba(255,255,255,0.03)';
    el.textContent = `${new Date().toLocaleString()} — ${text}`;
    activityList.prepend(el);
  }

  // Chart — simple bar for count of risk types
  const ctx = document.getElementById('riskChart')?.getContext('2d');
  let chart;
  const chartData = {labels:['Low','Medium','High'], datasets:[{label:'Predictions',data:[0,0,0]}]};
  if(ctx){
    chart = new Chart(ctx, {type:'bar',data:chartData,options:{responsive:true,plugins:{legend:{display:false}}}});
  }

  function pushToChart(pred){
    if(!chart) return;
    const idx = pred.risk === 'High' ? 2 : (pred.risk === 'Medium' ? 1 : 0);
    chart.data.datasets[0].data[idx] += 1;
    chart.update();
  }

});
