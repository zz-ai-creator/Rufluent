import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, FluentProvider, webDarkTheme, webLightTheme, MessageBar, MessageBarBody,
  Persona, PresenceBadge, Rating, RatingDisplay, Toast, ToastBody, ToastTitle} from '@fluentui/react-components'

const palette = {
  color: '#284e82',
  '--colorNeutralForeground1': '#482469',
  '--colorNeutralForeground2': '#a34719',
  '--colorNeutralForeground3': '#276e44',
  '--colorNeutralForegroundInverted': '#5fbaed',
  '--colorNeutralForegroundInverted2': '#ffe19a',
  '--colorBrandForegroundInverted': '#76f29e',
  '--colorNeutralBackground1': '#f2eaf7',
  '--colorNeutralBackgroundInverted': '#312341',
  '--colorNeutralBackground6': '#bfd7c8',
  '--colorBrandForeground1': '#bd245b',
  '--colorBrandBackground2': '#ffcece',
  '--colorPaletteMarigoldBorderActive': '#0f4d88',
  '--colorPaletteMarigoldBackground2': '#c3dafc',
  '--colorPaletteMarigoldBackground3': '#d25c28',
  '--colorPaletteRedBackground3': '#832fb8',
  '--colorPaletteLightGreenForeground3': '#007c86',
  '--colorPaletteBerryForeground3': '#b73a65',
  '--colorNeutralBackground3': '#fff3c3',
  '--colorNeutralStroke1': '#a9671a',
  '--colorStatusSuccessForeground1': '#075a59',
  '--colorStatusWarningForeground3': '#67388f',
  '--colorStatusDangerForeground1': '#a72937',
  '--colorStatusSuccessBackground1': '#e3f1f2',
  '--colorStatusWarningBackground1': '#ede3fb',
  '--colorStatusDangerBackground1': '#ffe3d1',
  '--colorStatusSuccessBorder1': '#068e94',
  '--colorStatusWarningBorder1': '#7847a6',
  '--colorStatusDangerBorder1': '#d65125',
}
const column = {display:'flex',flexDirection:'column',alignItems:'flex-start',gap:16}
const mark = <svg width={16} height={16} viewBox="0 0 16 16"><path fill="currentColor" d="M1 1H15V6H6V15H1Z"/></svg>

function Status(){
  const [custom,setCustom] = React.useState(true)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{height:'100vh',boxSizing:'border-box',padding:16,...column}}>
    <Button onClick={()=>setCustom(!custom)}>Change palette</Button>
    <div style={{display:'flex',gap:32,...(custom?palette:{})}}>
      <div style={column}>
        <div style={{display:'flex',gap:8}}>
          {['available','busy','away','offline','unknown','out-of-office','blocked','do-not-disturb'].map(status=>
            <div key={status} role="group" aria-label={status}><PresenceBadge status={status} size="large"/></div>)}
        </div>
        <div role="group" aria-label="Person">
          <Persona name="Ari Chan" secondaryText="Design" presenceOnly presence={{status:'available'}}/>
        </div>
        {['neutral','brand','marigold'].map((color,i)=>
          <div key={color} role="group" aria-label={color}><RatingDisplay value={i+1.5} count={12+i} color={color}/></div>)}
        <div role="group" aria-label="editable"><Rating aria-label="Rate" value={3} color="brand"/></div>
      </div>
      <div style={{...column,width:304,alignItems:'stretch'}}>
        {['info','success','warning','error'].map((intent,i)=>
          <div key={intent} role="group" aria-label={intent}>
            <MessageBar intent={intent}><MessageBarBody>
              {['Updated today','File saved','Review edits','Unable to save'][i]}
            </MessageBarBody></MessageBar>
          </div>)}
        {['normal','inverted'].map(appearance=>
          <div key={appearance} role="group" aria-label={appearance}>
            <Toast appearance={appearance==='normal'?undefined:appearance}>
              <ToastTitle media={mark} action={<span>Undo</span>}>Complete</ToastTitle>
              <ToastBody subtitle="Just now">Archive ready</ToastBody>
            </Toast>
          </div>)}
      </div>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Status/>)
