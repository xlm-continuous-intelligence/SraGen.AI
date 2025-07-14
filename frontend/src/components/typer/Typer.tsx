import { TypeAnimation } from 'react-type-animation';

const Typer = () => {
  return (
    <TypeAnimation
      sequence={[
        // Same substring at the start will only be typed out once, initially
        'Validation',
        1000, // wait 1s before replacing "Mice" with "Hamsters"
        'Optimization',
        1000,
        'Risk Reduction',
        1000,
        'Innovation',
        1000
      ]}
      wrapper="span"
      speed={50}
      style={{ 
        fontSize: '1em', 
        display: 'inline-block', 
        color: '#06c286',
        width: '120px',
        textAlign: 'left'
      }}
      repeat={Infinity}
    />
  );
};

export default Typer;