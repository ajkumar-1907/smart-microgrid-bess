My first microgrid simulation passed the one-cycle RMS voltage check. Then I looked at the instantaneous waveform and saw the bus drop to 3.39 V.

I started with a G+2 office electrical design in Delhi, added six EV charging points, and built a solar and battery microgrid around the same transformer.

I reduced simulated time outside the ±10% voltage band from 1.587 ms to zero across three event windows by combining battery load sharing with a 5 ms ramp on a flexible 20 kW load.

It took four experiments to understand why. Tuning the controller improved settling time, but the idle converter still couldn't take over instantly. Sharing the load before the outage solved the first dip. Ramping the flexible load addressed the other two events.

There was a trade-off. Sharing load uses battery energy before the outage, and some real loads switch abruptly. Those are the questions I'd test next.

I documented the MATLAB and Simscape models, the failed diesel-transfer runs and the solver checks in the repository.

#ElectricalEngineering #Microgrid #BESS #Simulink #DTU
