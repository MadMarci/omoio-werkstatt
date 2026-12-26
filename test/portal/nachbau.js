(() => {
  const cbs = new Map(); let ids = 0; window.__held = []; window.__calls = [];
  const E = {name:'',series:null,movement:null,class:null,terrain:null,partner:null,battle_class:null,casing:null,holds:null};
  const O = (name,id,variant,element,more={}) => ({...E,name,id,variant,plain:variant===0,element,kind:'character',half:null,same_look:false,edition:null,...more});
  const half = (n,id,el,mv) => [O(n+' (Top)',id+1000,0,el,{half:'top'}),O(n+' (Bottom)',id,0,el,{half:'bottom',movement:mv})];
  const offers = [O('Spyro',16,0,'magic'),O('Pop Fizz',108,0,'magic'),O('Eruptor',9,0,'fire'),O('Ignitor',10,0,'fire'),O('Lightning Rod',3,0,'air'),O('Chop Chop',30,0,'undead'),O('Series 2 Stealth Elf',26,6145,'life',{plain:false}),O('Gill Grunt',14,0,'water'),O('Drill Sergeant',21,0,'tech'),O('Prism Break',7,0,'earth'),
    ...half('Boom Jet',1000,'air','rocket'),...half('Blast Zone',1004,'fire','rocket'),...half('Night Shift',1012,'undead','teleport'),...half('Freeze Blade',1014,'water','speed'),...half('Wash Buckler',1015,'water','climb'),
    {...O('Anvil Rain',200,0,null),kind:'item'},{...O('Dragon\'s Peak',300,0,null),kind:'adventure'}];
  const st = window.__st = JSON.parse(localStorage.st || 'null') || { fav: [], pairs: [{top:[2000,0],bottom:[1012,0]},{top:[2004,0],bottom:[1015,0]}], favPairs: [] };
  const keep = () => { localStorage.st = JSON.stringify(st); };
  const saved = localStorage.leer ? [] : ['Eruptor','Series 2 Stealth Elf','Lightning Rod','Boom Jet (Top)','Night Shift (Bottom)','Boom Jet (Bottom)','Chop Chop','Pop Fizz','Blast Zone (Top)','Wash Buckler (Bottom)'];
  const portal = Array(16).fill(''); (window.__start||[]).forEach((n,i)=>portal[i]=n); const off=[];
  const eq = (a,b) => JSON.stringify(a)===JSON.stringify(b);
  const A = {
    pads_held: () => window.__held, pads_connected: () => [{device:'x',name:'Xbox',handler:'XInput',family:'xbox'}],
    get_settings: () => ({buttons_shown_as:'xbox'}), portal_button: () => window.__opener || 'Guide', portal_menu_family: () => 'xbox', portal_menu_note: () => null,
    portal_game: () => 'swapforce', portal_made_figures: () => ({check:'none',pack:''}), portal_guests: () => window.__gast||[], late_pad_note: () => null,
    figure_pictures: () => ({folder:'',names:[],elsewhere:{},to_get:false}),
    figures: () => saved.map(n => { const o = offers.find(o=>o.name===n); return {...o,path:'C:\\f\\'+n+'.sky',brought:false,been_on:false,favourite:st.fav.includes('C:\\f\\'+n+'.sky')}; }),
    villains: () => [], last_figure: () => off.length?[{files:off.slice(window.__paar?-2:-1),beside:[]}]:[], figure_characters: () => offers, portal_figures: () => [...portal],
    swapper_pairs: () => structuredClone(st.pairs), favourite_pairs: () => structuredClone(st.favPairs),
    favourite_figure: ({path,on}) => { st.fav = st.fav.filter(p=>p!==path); if(on) st.fav.push(path); keep(); },
    favourite_pair: ({pair,on}) => { st.favPairs = st.favPairs.filter(p=>!eq(p,pair)); if(on) st.favPairs.unshift(pair); keep(); },
    forget_pair: ({pair}) => { st.pairs = st.pairs.filter(p=>!eq(p,pair)); st.favPairs = st.favPairs.filter(p=>!eq(p,pair)); keep(); },
    note_pair: () => {},
    portal_load: ({slot,figure}) => { portal[slot] = figure.split('\\').pop().replace('.sky',''); return [...portal]; },
    portal_clear: ({slot}) => { off.push('C:\\f\\'+portal[slot]+'.sky'); portal[slot]=''; return [...portal]; },
    run_here: () => ({run:window.__run||null,others:[],unread:0,slots:[],game:'swapforce'}), modes_opening: () => null, close_portal_menu: () => {},
  };
  window.__TAURI_EVENT_PLUGIN_INTERNALS__ = { unregisterListener(){} };
  window.__TAURI_INTERNALS__ = { metadata:{currentWindow:{label:'portal'},currentWebview:{windowLabel:'portal',label:'portal'}}, convertFileSrc:p=>p,
    transformCallback(cb){ cbs.set(++ids,cb); return ids; }, unregisterCallback(){},
    async invoke(c,a){ if(c.startsWith('plugin:event')) return 1; if(c!=='pads_held') window.__calls.push([c,a]); if(!A[c]) { console.log('FEHLT '+c); throw 'no '+c; } return A[c](a); } };
})();
