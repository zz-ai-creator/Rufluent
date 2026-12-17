import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'
function Gallery(){
  const [count,setCount]=React.useState(0)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{height:360,boxSizing:'border-box',padding:16,display:'flex',flexDirection:'column',alignItems:'start',gap:16}}>
    {['small','medium','large'].flatMap(size=>['before','after'].map(position=>
      <Button key={size+position} size={size} icon={<span>+</span>} iconPosition={position}
        aria-label={size+' '+position} onClick={()=>setCount(n=>n+1)}>Save</Button>))}
    <span>Count {count}</span>
  </FluentProvider>
}
createRoot(document.querySelector('main')).render(<Gallery/>)
