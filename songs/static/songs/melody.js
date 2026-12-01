/* Render and play the shared tune and anchor comments to notes. */
(() => {
  let audio;
  let stopABC=null;
  let playbackGeneration=0;
  function stopPlayback(){playbackGeneration++;stopABC?.();stopABC=null;if(audio){audio.close();audio=null;}}
  window.addEventListener('playback:recording',stopPlayback);
  async function play(abc) {
    document.querySelectorAll('audio').forEach(recording=>recording.pause());
    stopPlayback();
    if(window.BarMaker?.playABC){const generation=playbackGeneration;const stop=await window.BarMaker.playABC(abc);if(generation!==playbackGeneration)stop();else stopABC=stop;return;}
    audio = new (window.AudioContext || window.webkitAudioContext)();
    audio.resume();
    const unit = Number((abc.match(/^Q:1\/4=(\d+)/m)||[])[1] || 100);
    const body = abc.split('\n').filter(l=>!/^\w:/.test(l)).join(' ');
    const notes = [...body.matchAll(/([A-Ga-gz])([,']?)(\d*(?:\/\d*)?)/g)];
    let start = audio.currentTime + .1;
    notes.forEach(match => {
      let duration = 1;
      if (match[3].includes('/')) { const [a,b] = match[3].split('/'); duration = Number(a||1)/Number(b||2); }
      else duration = Number(match[3]||1);
      duration = Math.min(8,Math.max(.125,duration)) * 60/unit;
      if (match[1] !== 'z') {
        const semis = {C:0,D:2,E:4,F:5,G:7,A:9,B:11};
        const midi=60+semis[match[1].toUpperCase()]+(match[1]===match[1].toLowerCase()?12:0)+(match[2]==="'"?12:match[2]===','?-12:0);
        const oscillator=audio.createOscillator(), gain=audio.createGain();
        oscillator.type='triangle'; oscillator.frequency.value=440*Math.pow(2,(midi-69)/12);
        gain.gain.setValueAtTime(0,start);gain.gain.linearRampToValueAtTime(.16,start+.015);gain.gain.exponentialRampToValueAtTime(.001,start+duration*.9);
        oscillator.connect(gain);gain.connect(audio.destination);oscillator.start(start);oscillator.stop(start+duration);
      }
      start += duration;
    });
  }
  function preview(container,abc) {
    container.replaceChildren();
    const paper=document.createElement('div');container.append(paper);
    if (window.ABCJS) ABCJS.renderAbc(paper,abc,{responsive:'resize',clickListener:(element)=>{
      const anchor=document.querySelector('#comment-anchor'),scope=document.querySelector('#comment-scope');
      if(anchor && element.startChar !== undefined) {anchor.value=`Tune characters ${element.startChar}–${element.endChar}: ${abc.slice(element.startChar,element.endChar)}`;scope.value='tune';window.dispatchEvent(new Event('comment:anchor'));}
    }});
    else paper.textContent='Notation renderer unavailable. Melody source is preserved.';
    const playButton=document.createElement('button');playButton.type='button';playButton.textContent='▶ Play melody';playButton.onclick=()=>play(abc).catch(error=>{let message=container.querySelector('.playback-error');if(!message){message=document.createElement('p');message.className='playback-error';message.setAttribute('role','status');container.append(message);}message.textContent=error.message;});container.append(playButton);
    const stop=document.createElement('button');stop.type='button';stop.textContent='■ Stop';stop.onclick=stopPlayback;container.append(stop);
  }
  window.addEventListener('melody:refresh',event=>preview(event.detail.container,event.detail.content));
  document.querySelectorAll('.music-display').forEach(el=>{if(el.dataset.content) preview(el,el.dataset.content);else el.textContent='No melody yet.';});
})();
