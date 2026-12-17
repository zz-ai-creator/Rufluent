import * as React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme} from '@fluentui/react-components';
import {DocumentRegular,ChevronDownRegular,ChevronRightRegular} from '@fluentui/react-icons';
import Border from './stories/Theme/borderRadii/index.mdx';
import Colors from './stories/Theme/colors/index.mdx';
import Fonts from './stories/Theme/fonts/index.mdx';
import Shadows from './stories/Theme/shadows/index.mdx';
import Spacing from './stories/Theme/spacing/index.mdx';
import Stroke from './stories/Theme/strokeWidths/index.mdx';
import Typography from './stories/Theme/typography/index.mdx';
import {ThemeDesigner} from './vendor/ThemeDesigner';
const entries={'Border Radii':Border,Colors,Fonts,Shadows,Spacing,'Stroke Widths':Stroke,Typography,'Theme Designer':ThemeDesigner};
const names=Object.keys(entries);
function App(){
 const [page,setPage]=React.useState(names.includes(decodeURIComponent(location.hash.slice(1)))?decodeURIComponent(location.hash.slice(1)):'Fonts');
 const [open,toggle]=React.useState(true);
 React.useEffect(()=>{const change=()=>{const name=decodeURIComponent(location.hash.slice(1));if(names.includes(name)){setPage(name);window.scrollTo(0,0)}};window.addEventListener('hashchange',change);return ()=>window.removeEventListener('hashchange',change)},[]);
 const Content=entries[page];
 return <FluentProvider theme={webLightTheme}><div className="shell">
 <nav aria-label="Theme"><button onClick={()=>toggle(!open)} aria-expanded={open}>{open?<ChevronDownRegular/>:<ChevronRightRegular/>}Theme</button>
 {open&&names.map(name=><a key={name} href={'#'+encodeURIComponent(name)} aria-current={name===page?'page':undefined}><DocumentRegular/>{name}</a>)}</nav>
 <main id="storybook-docs" className={page==='Theme Designer'?'designer':'docs'}><div className="sbdocs-content"><Content/></div></main>
 </div></FluentProvider>
}
createRoot(document.getElementById('root')).render(<App/>);
