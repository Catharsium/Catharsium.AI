# ah.nl in the built-in browser

Tested on 16 December 2026. Run the snippets with `javascript_tool`. If a selector no longer works, read the page with `read_page` or `find`, do the step by clicking, and tell the user that this file needs an update.

Decline the cookie notice with "Weigeren".

## Search: sizes, prices and offers

Works from any ah.nl page, many queries in one call. Set `Q` to the family name and its query.

```js
const Q={'basmatirijst':'basmatirijst','gele uien':'gele uien'}; const out={};
for(const q of Object.values(Q)){const d=new DOMParser().parseFromString(await (await fetch('/zoeken?query='+encodeURIComponent(q))).text(),'text/html');
out[q]=[...new Set([...d.querySelectorAll('a[href*="/product/wi"]')].map(a=>a.getAttribute('href').match(/wi\d+/)[0]+'|'+(a.getAttribute('aria-label')||'')))].filter(x=>!/Advertentie/.test(x)).slice(0,18);
await new Promise(r=>setTimeout(r,300));} JSON.stringify(out)
```

The output is the input for `refresh`: `{"query": ["wi197585|AH Basmatirijst, Nutri-Score B, 1 kilogram €1.89, Prijsfavoriet"]}`. Keep the label text exactly as it is; offers are read from it.

## Read the basket

Open `https://www.ah.nl/mijnlijst` first. This is both the shopping list and the basket.

```js
const W=ms=>new Promise(r=>setTimeout(r,ms)); for(let i=0;i<30&&!document.querySelector('[data-testid="myl-lane-product"]')&&!/nog leeg/.test(document.querySelector('main')?.innerText||'');i++)await W(300); await W(1500);
const c={},x=[]; for(const r of document.querySelectorAll('[data-testid="myl-lane-product"]')){const a=r.querySelector('a[href*="/product/wi"]'),q=r.querySelector('input[name="quantity"]'); if(a&&q)c[a.getAttribute('href').match(/wi\d+/)[0]]=+q.value; else x.push(r.innerText.replace(/\s+/g,' ').slice(0,80));}
JSON.stringify({cart:c,unreadable:x,total:document.querySelector('[data-testid="myl-receipt-total-price"]')?.innerText,loggedIn:![...document.querySelectorAll('header a,header button')].some(e=>e.innerText.trim()==='Inloggen')})
```

Save only `cart` as `before.json` or `after.json`. An empty `cart` counts as empty only if the page says the basket is "nog leeg"; otherwise read again. `unreadable` holds free-text notes; show them to the user.

## Set the quantity of one product

Open `https://www.ah.nl/producten/product/<id>`, then run this with the wanted quantity. 0 removes the product. Put several navigate + script pairs in one `browser_batch`.

```js
const TARGET=1; const W=ms=>new Promise(r=>setTimeout(r,ms)),$=s=>document.querySelector(s),H='[data-testid="pdp-hero-basket-actions';
for(let i=0;i<30&&!$(H+'"]');i++)await W(300); await W(1200); [...document.querySelectorAll('button')].find(b=>b.innerText.trim()==='Weigeren')?.click();
const q=()=>+($(H+'-quantity-stepper"] input')?.value||0); const start=q();
for(let i=0;i<40&&q()!==TARGET;i++){const c=q(); const b=c===0?$(H+'-add-to-cart-button"]'):$(H+'-quantity-stepper"] [data-testid="quantity-stepper-'+(c<TARGET?'increase':'decrease')+'-button"]'); if(!b)break; b.click(); for(let j=0;j<12&&q()===c;j++)await W(250); await W(500);}
JSON.stringify({id:location.pathname.match(/wi\d+/)[0],start,now:q(),ok:q()===TARGET})
```

If `ok` is false, the product is probably unavailable. Look at the page before trying again.

The product page also has shelf life ("minimaal N dagen houdbaar"), storage advice and, in `script[type="application/ld+json"]`, price, size and availability.
