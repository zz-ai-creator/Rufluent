import React from 'react'
import {createRoot} from 'react-dom/client'
import {ImageSwatch,EmptySwatch,SwatchPickerRow,SwatchPicker,ColorSwatch,Button,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

const swatches=[['Red','#c4314b'],['Blue','#0078d4'],['Mint','#00ad56'],['Gold','#f7b500']]
const palette={
  '--colorBrandStroke1':'#c05c13','--colorCompoundBrandStrokeHover':'#993b00',
  '--colorCompoundBrandStrokePressed':'#622500','--colorStrokeFocus1':'#ffedcc',
  '--colorStrokeFocus2':'#48186c','--colorNeutralForegroundInverted':'#391652',
  '--borderRadiusMedium':'6px'
}
function Page(){
  const [history,append]=React.useReducer((s,x)=>s+x,'')
  function change(_,data){append('['+data.selectedValue+']')}
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{padding:24,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:16}}>
      <Button>Before</Button>
      {window.sizes?<>{['extra-small','large'].map((size,i)=>
        <SwatchPicker key={size} aria-label={size} size={size} shape={i?'circular':'rounded'} spacing={i?'medium':'small'}
          selectedValue={i?'Red':undefined} onSelectionChange={change}>
          {swatches.slice(0,3).map(([name,color])=><ColorSwatch key={name} aria-label={name+' '+size} value={name} color={color} disabled={name==='Mint'}/>)}
        </SwatchPicker>)}</>:window.media?<SwatchPicker aria-label="Patterns" defaultSelectedValue="Red" onSelectionChange={change}
          style={window.brand?palette:undefined} shape={window.brand?'rounded':undefined}>
        <ColorSwatch color="#c4314b" aria-label="Red" value="Red"/>
        <ImageSwatch src="./bands.svg" aria-label="Bands" value="Bands"/>
        <EmptySwatch aria-label="Add pattern" onClick={()=>append('!')}/>
        {window.brand?<ColorSwatch aria-label="Mint" value="Mint" color="#00ad56" disabled/>:null}
      </SwatchPicker>:window.grid?<SwatchPicker aria-label="Grid colors" layout="grid" shape="rounded" selectedValue="Blue" onSelectionChange={change}>
        {[swatches.slice(0,2),swatches.slice(2)].map(row=><SwatchPickerRow key={row[0][0]}>
          {row.map(([name,color])=><ColorSwatch key={name} aria-label={name} value={name} color={color}/>)}
        </SwatchPickerRow>)}
      </SwatchPicker>:<>
      <SwatchPicker aria-label="Palette" defaultSelectedValue="Blue" onSelectionChange={change}>
        {swatches.map(([name,color])=><ColorSwatch key={name} aria-label={name} value={name} color={color} disabled={name==='Mint'}/>)}
      </SwatchPicker>
      <SwatchPicker aria-label="Accent" size="small" spacing="small" shape="circular" onSelectionChange={change}>
        {swatches.slice(0,3).map(([name,color])=><ColorSwatch key={name} aria-label={name+' accent'} value={name} color={color}/>)}
      </SwatchPicker>
      </>}
      <Button>After</Button>
      <span id="log">History {history}.</span>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
