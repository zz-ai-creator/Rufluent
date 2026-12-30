import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,SearchBox,webLightTheme,webDarkTheme} from '@fluentui/react-components'

const fields=[
  ['Files','medium','outline'],['Offline','small','outline',{disabled:true,defaultValue:'Draft'}],
  ['Locked','large','outline',{readOnly:true,defaultValue:'Report'}],
  ['Notes','small','filled-darker'],['People','large','filled-lighter'],
  ['Issues','medium','underline',{'aria-invalid':true}]
]
window.trace=[]
createRoot(document.getElementById('app')).render(
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{display:'flex',flexDirection:'column',alignItems:'flex-start',gap:16,padding:16}}>
      {fields.map(([label,size,appearance,props])=>
        <SearchBox key={label} aria-label={label} placeholder={label} size={size}
          appearance={appearance} root={{style:{width:240}}} {...props}
          onChange={(e,d)=>window.trace.push(['react',label,e.type,d.value])}/>)}
    </div>
  </FluentProvider>
)
