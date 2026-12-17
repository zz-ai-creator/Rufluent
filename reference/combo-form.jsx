import React from "react";
import {createRoot} from "react-dom/client";
import {flushSync} from "react-dom";
import {Combobox,Dropdown,Option,FluentProvider,webLightTheme} from "@fluentui/react-components";
const root=createRoot(document.getElementById("root"));
window.mount=(c,i)=>{
 const Control=c.button?Dropdown:Combobox;
 const log=[];
 let submitted=0;
 flushSync(()=>root.render(<FluentProvider theme={webLightTheme} dir={c.rtl?"rtl":"ltr"}>
  <form key={i} onSubmit={e=>{e.preventDefault();submitted++}}>
   <button type="button">Previous</button>
   <Control {...(c.button?{}:{onInput:e=>log.push(["input",e.target.value]),onChange:e=>log.push(["change",e.target.value]),minLength:c.min,maxLength:c.max,pattern:c.pattern,freeform:c.free,readOnly:c.locked})} name="阶段" required clearable={!c.multi} disabled={c.disabled} multiselect={c.multi}
     style={{position:'absolute',left:24,top:24,width:252}} onOptionSelect={(_,d)=>log.push(d.optionValue??'-')}>
    <Option value="design">Design</Option><Option value="old" disabled>Archive</Option>
    <Option value="check">Review</Option><Option value="send">Publish</Option>
   </Control>
   <button type="button">Next</button><button type="button">Last</button>
  </form>
 </FluentProvider>));
 const el=document.querySelector('[role=combobox]'),form=document.querySelector('form');
 let failures=0;
 el.addEventListener("invalid",()=>failures++);
 window.read=()=>[el.getAttribute('aria-expanded')==='true',c.button?el.innerText:el.value,el.willValidate&&el.validity.valueMissing,[...new FormData(form)],log.slice(),document.activeElement===el,document.activeElement.classList.contains('fui-Dropdown__clearButton'),document.activeElement.classList.contains('fui-Combobox__expandIcon'),el.willValidate,el.validity.tooShort,el.validity.patternMismatch,el.validity.customError,el.checkValidity(),failures,submitted,
  c.range?[el.selectionStart,el.selectionEnd].map(n=>new TextEncoder().encode(el.value.slice(0,n)).length):null,
  [...document.querySelectorAll('.fui-Option')].findIndex(option=>option.getClientRects().length>0 && option.hasAttribute('data-activedescendant-focusvisible')),
  [...document.querySelectorAll('.fui-Option')].findIndex(option=>option.id===el.getAttribute('aria-activedescendant'))];
 el.focus();
};
