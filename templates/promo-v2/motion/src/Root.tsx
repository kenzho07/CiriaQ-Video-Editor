import {Composition} from 'remotion';
import {Main} from './Main';
import data from './data.json';

export const Root = () => (
  <Composition id="Main" component={Main} durationInFrames={Math.round(data.total * 30)} fps={30} width={1920} height={1080} />
);
