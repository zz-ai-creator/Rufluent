import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,webLightTheme,SwatchPicker,ColorSwatch} from '@fluentui/react-components';

const root=createRoot(document.getElementById('root'));
window.mount=({reverse,rtl,mask,tab})=>{
  window.historyLog=[];
  flushSync(()=>root.render(<FluentProvider theme={webLightTheme} dir={rtl?'rtl':'ltr'}>
    <button id="before">Before</button>
    <SwatchPicker aria-label="Palette" focusMode={tab?'tab':'arrow'} defaultSelectedValue="C"
      onSelectionChange={(_,data)=>historyLog.push(data.selectedValue)}>
      {['A','B','C','D'].map((v,i)=><ColorSwatch key={v} value={v} aria-label={v}
        disabled={!!(mask&(1<<i))} color="#4674bb"/>)}
    </SwatchPicker>
    <button id="after">After</button>
  </FluentProvider>));
  document.getElementById(reverse?'after':'before').focus();
};
