import React from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { Colors } from '../../constants/colors';

interface AmjLogoProps {
  size?: number;
  light?: boolean;
}

/**
 * AMJ Dental Care Logo.
 * Uses a properly proportioned container and auto-fitting single-line text so A, M, and J are always fully visible.
 */
export const AmjLogo: React.FC<AmjLogoProps> = ({ size = 56, light = false }) => {
  const width = Math.round(size * 1.15);
  return (
    <View
      style={[
        styles.box,
        {
          width,
          height: size,
          borderRadius: Math.round(size * 0.22),
          backgroundColor: light ? Colors.white : Colors.primaryNavy,
          borderColor: Colors.brightCyan,
        },
      ]}
    >
      <Text
        numberOfLines={1}
        adjustsFontSizeToFit
        minimumFontScale={0.6}
        style={[
          styles.text,
          {
            fontSize: Math.round(size * 0.28),
            color: light ? Colors.primaryNavy : Colors.white,
          },
        ]}
      >
        AMJ
      </Text>
    </View>
  );
};

const styles = StyleSheet.create({
  box: {
    borderWidth: 2,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 6,
  },
  text: {
    fontWeight: '800',
    letterSpacing: 0.5,
    textAlign: 'center',
  },
});
