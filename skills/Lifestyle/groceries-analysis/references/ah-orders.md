# Orders on ah.nl

Tested on 16 December 2026. Run the snippets with `javascript_tool` in the built-in browser, logged in. Open at most 6 orders per batch and not several batches in a row: AH blocks a browser that asks for too much ("Access blocked"). If that happens, stop, save what you have and continue another day.

## List of orders

Open `https://www.ah.nl/mijnbestellingen`.

```js
const W=ms=>new Promise(r=>setTimeout(r,ms)); for(let i=0;i<40;i++){const b=[...document.querySelectorAll('main button')].find(b=>/Toon (al|meer)/i.test(b.innerText)); if(!b)break; b.click(); await W(1500);}
JSON.stringify([...document.querySelectorAll('main a[href^="/mijnbestellingen/"]')].filter(a=>/\d+$/.test(a.getAttribute('href'))).map(a=>a.getAttribute('href').split('/').pop()+'|'+(a.innerText.match(/\w+dag \d+ \w+/)||[''])[0]+'|'+(/Bezorgd/.test(a.innerText)?'bezorgd':'open')))
```

Dates have no year. The list runs from new to old, so work the year out from the order. This returns the date and status only, not the address.

## One order

The page is filled by script, so `fetch` does not work; open each order. Collect several orders in one `browser_batch`: for each one navigate to `https://www.ah.nl/mijnbestellingen/<number>` and run this. It keeps the lines in the browser for a moment, which saves a lot of output.

```js
const R='[data-testid="order-products-row"]';let p=-1,c;for(let i=0;i<40;i++){c=document.querySelectorAll(R).length;if(c&&c===p)break;p=c;await new Promise(r=>setTimeout(r,600));}
const S=JSON.parse(localStorage.getItem('ghx')||'{}');S[location.pathname.split('/').pop()]=[...document.querySelectorAll(R)].map(x=>{const a=x.querySelector('a[href*="/product/wi"]');return a?[a.getAttribute('href').match(/wi\d+/)[0],+x.querySelector('[data-testid="list-products-quantity"]').innerText,a.getAttribute('aria-label')]:['?',0,x.innerText.slice(0,60)]});localStorage.setItem('ghx',JSON.stringify(S));c
```

Then print everything per product and clean up. Fill `D` with order number and date.

```js
const S=JSON.parse(localStorage.getItem('ghx'));const D={'123456789':'2026-12-10'};const P={};
for(const[o,r]of Object.entries(S))for(const[i,q,l]of r){P[i]??=[l.replace(/, Nutri-Score \w/,'').replace(/\s*(Van )?€.*$/,''),[]];P[i][1].push((D[o]||o)+'x'+q);}
localStorage.removeItem('ghx');Object.entries(P).map(([i,[l,b]])=>i+'|'+l+'|'+b.join(' ')).join('\n')
```
