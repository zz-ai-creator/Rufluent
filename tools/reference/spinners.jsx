import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,Spinner,webDarkTheme,webLightTheme} from '@fluentui/react-components'

const sizes=['extra-tiny','tiny','extra-small','small','medium','large','extra-large','huge']
const positions=['after','before','above','below']
function Column({inverted}){
  return <div style={{width:200,backgroundColor:inverted?'#0f6cbd':undefined}}>
    {sizes.map((size,i)=><div key={size} style={{height:84,display:'flex',flexDirection:'column',justifyContent:'center'}}>
      <Spinner size={size} appearance={inverted?'inverted':'primary'} labelPosition={positions[i%4]}
        label={(inverted?'Sync ':'Load ')+i}/>
    </div>)}
  </div>
}
createRoot(document.body).render(<FluentProvider theme={window.dark?webDarkTheme:webLightTheme} style={{display:'flex'}}>
  <Column inverted={false}/><Column inverted/>
</FluentProvider>)
