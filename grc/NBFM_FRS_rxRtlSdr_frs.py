# FRS (Family Radio Service) functions

def channelToFrequencyOffset_Hz(channel, base_Hz):

    # Input parameters:

    # - "channel" = FRS channel number (1-22)
    # - "base_Hz" = base frequency in Hz
    # Return value:
    # - frequency offset (in Hz) of the channel from the 
    #   base frequency
    if 1 <= channel <= 7:     # Group A 
        return (462.5625E6 + 0.025E6*(channel-1) - base_Hz)
    elif 15 <= channel <= 22: # Group B
        return (462.5500E6 + 0.025E6*(channel-15) - base_Hz)
    elif 8 <= channel <= 14:  # Group C
        return (467.5625E6 + 0.025E6*(channel-8) - base_Hz)
    else:
        print('invalid FRS channel "{}"'.format(channel))
        return 0

def channelToFrequency_Hz(channel):
    # Input parameter:
    # - "channel" = FRS channel number (1-22)
    # Return value:
    # - FRS channel frequency (in Hz)

    if 1 <= channel <= 7:     # Group A
        return (462.5625E6 + 0.025E6*(channel-1))
    elif 15 <= channel <= 22: # Group B
        return (462.5500E6 + 0.025E6*(channel-15))
    elif 8 <= channel <= 14:  # Group C
        return (467.5625E6 + 0.025E6*(channel-8))
    else:
        print('invalid FRS channel "{}"'.format(channel))
        return 0

def channelToBaseFreq(channel, baseFreqGroupAB, baseFreqGroupC):
    # Input parameters:
    # - "channel" = FRS channel number (1-22)
    # - "baseFreqGroupAB" = base frequency used for Groups A and B
    # - "baseFreqGroupC" = base frequency used for Group C
    # Return value:
    # - "baseFreqGroupAB" if channel belongs to Group A or B,
    #   "baseFreqGroupC" if channel belongs to Group C, otherwise
    #   return 0 and print an error message
    if 1 <= channel <= 7 or  15 <= channel <= 22: # Group A or Group B
        return baseFreqGroupAB
    elif 8 <= channel <= 14: # Group C
        return baseFreqGroupC
    else:
        print('invalid FRS channel "{}"'.format(channel))
        return 0
