import React, { useState } from 'react';
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  ScrollView,
  KeyboardAvoidingView,
  Platform,
  Alert,
} from 'react-native';
import { useRouter, useLocalSearchParams } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { StatusBar } from 'expo-status-bar';
import * as ImagePicker from 'expo-image-picker';
import axios from 'axios';
import AsyncStorage from '@react-native-async-storage/async-storage';

const API_URL = process.env.EXPO_PUBLIC_BACKEND_URL;

export default function CreateBookingScreen() {
  const router = useRouter();
  const { serviceId, serviceName } = useLocalSearchParams();
  
  const [step, setStep] = useState(1);
  const [loading, setLoading] = useState(false);

  // Form data
  const [patientName, setPatientName] = useState('');
  const [patientAge, setPatientAge] = useState('');
  const [patientGender, setPatientGender] = useState('Male');
  const [condition, setCondition] = useState('');
  const [serviceDate, setServiceDate] = useState('');
  const [serviceTime, setServiceTime] = useState('');
  const [durationHours, setDurationHours] = useState('2');
  const [sessions, setSessions] = useState('1');
  const [address, setAddress] = useState('');
  const [prescriptions, setPrescriptions] = useState<string[]>([]);
  const [specialRequirements, setSpecialRequirements] = useState('');
  const [emergencyContact, setEmergencyContact] = useState('');

  const pricePerHour = 750;
  const totalPrice = parseFloat(durationHours) * parseInt(sessions) * pricePerHour;

  const pickImage = async () => {
    const permissionResult = await ImagePicker.requestMediaLibraryPermissionsAsync();
    
    if (!permissionResult.granted) {
      Alert.alert('Permission Required', 'Please allow access to your photos');
      return;
    }

    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ImagePicker.MediaTypeOptions.Images,
      allowsEditing: true,
      quality: 0.5,
      base64: true,
    });

    if (!result.canceled && result.assets[0].base64) {
      setPrescriptions([...prescriptions, `data:image/jpeg;base64,${result.assets[0].base64}`]);
    }
  };

  const takePhoto = async () => {
    const permissionResult = await ImagePicker.requestCameraPermissionsAsync();
    
    if (!permissionResult.granted) {
      Alert.alert('Permission Required', 'Please allow access to your camera');
      return;
    }

    const result = await ImagePicker.launchCameraAsync({
      allowsEditing: true,
      quality: 0.5,
      base64: true,
    });

    if (!result.canceled && result.assets[0].base64) {
      setPrescriptions([...prescriptions, `data:image/jpeg;base64,${result.assets[0].base64}`]);
    }
  };

  const removePrescription = (index: number) => {
    setPrescriptions(prescriptions.filter((_, i) => i !== index));
  };

  const validateStep1 = () => {
    if (!patientName || !patientAge || !condition) {
      Alert.alert('Required Fields', 'Please fill in patient details');
      return false;
    }
    return true;
  };

  const validateStep2 = () => {
    if (!serviceDate || !serviceTime || !address || !emergencyContact) {
      Alert.alert('Required Fields', 'Please fill in all service details');
      return false;
    }
    return true;
  };

  const handleNext = () => {
    if (step === 1 && validateStep1()) {
      setStep(2);
    } else if (step === 2 && validateStep2()) {
      setStep(3);
    }
  };

  const handleBooking = async () => {
    setLoading(true);
    try {
      const token = await AsyncStorage.getItem('token');
      if (!token) {
        router.replace('/auth/login');
        return;
      }

      const bookingData = {
        service_category: serviceName as string,
        patient_name: patientName,
        patient_age: parseInt(patientAge),
        patient_gender: patientGender,
        condition,
        service_date: serviceDate,
        service_time: serviceTime,
        duration_hours: parseFloat(durationHours),
        sessions: parseInt(sessions),
        address,
        prescriptions,
        special_requirements: specialRequirements,
        emergency_contact: emergencyContact,
        total_price: totalPrice,
      };

      const response = await axios.post(`${API_URL}/api/bookings`, bookingData, {
        headers: { Authorization: `Bearer ${token}` },
      });

      // Process payment
      await axios.post(
        `${API_URL}/api/bookings/${response.data.id}/payment`,
        {},
        { headers: { Authorization: `Bearer ${token}` } }
      );

      Alert.alert(
        'Booking Confirmed!',
        `Your booking reference: ${response.data.reference_number}`,
        [{ text: 'OK', onPress: () => router.replace('/bookings') }]
      );
    } catch (error: any) {
      Alert.alert('Booking Failed', error.response?.data?.detail || 'Please try again');
    } finally {
      setLoading(false);
    }
  };

  return (
    <KeyboardAvoidingView
      style={styles.container}
      behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
    >
      <StatusBar style="light" />
      
      <View style={styles.header}>
        <TouchableOpacity onPress={() => router.back()} style={styles.backButton}>
          <Ionicons name="arrow-back" size={24} color="#fff" />
        </TouchableOpacity>
        <Text style={styles.headerTitle}>Book {serviceName}</Text>
        <View style={styles.placeholder} />
      </View>

      {/* Progress Indicator */}
      <View style={styles.progressContainer}>
        {[1, 2, 3].map((s) => (
          <View key={s} style={styles.progressStep}>
            <View style={[styles.progressCircle, s <= step && styles.progressCircleActive]}>
              <Text style={[styles.progressText, s <= step && styles.progressTextActive]}>
                {s}
              </Text>
            </View>
            {s < 3 && <View style={[styles.progressLine, s < step && styles.progressLineActive]} />}
          </View>
        ))}
      </View>

      <ScrollView style={styles.content} keyboardShouldPersistTaps="handled">
        {step === 1 && (
          <View style={styles.stepContainer}>
            <Text style={styles.stepTitle}>Patient Information</Text>

            <Text style={styles.label}>Patient Name *</Text>
            <TextInput
              style={styles.input}
              value={patientName}
              onChangeText={setPatientName}
              placeholder="Enter patient name"
            />

            <Text style={styles.label}>Age *</Text>
            <TextInput
              style={styles.input}
              value={patientAge}
              onChangeText={setPatientAge}
              placeholder="Enter age"
              keyboardType="number-pad"
            />

            <Text style={styles.label}>Gender *</Text>
            <View style={styles.genderContainer}>
              {['Male', 'Female', 'Other'].map((g) => (
                <TouchableOpacity
                  key={g}
                  style={[
                    styles.genderButton,
                    patientGender === g && styles.genderButtonActive,
                  ]}
                  onPress={() => setPatientGender(g)}
                >
                  <Text
                    style={[
                      styles.genderText,
                      patientGender === g && styles.genderTextActive,
                    ]}
                  >
                    {g}
                  </Text>
                </TouchableOpacity>
              ))}
            </View>

            <Text style={styles.label}>Medical Condition *</Text>
            <TextInput
              style={[styles.input, styles.textArea]}
              value={condition}
              onChangeText={setCondition}
              placeholder="Describe the condition"
              multiline
              numberOfLines={4}
            />
          </View>
        )}

        {step === 2 && (
          <View style={styles.stepContainer}>
            <Text style={styles.stepTitle}>Service Details</Text>

            <Text style={styles.label}>Service Date *</Text>
            <TextInput
              style={styles.input}
              value={serviceDate}
              onChangeText={setServiceDate}
              placeholder="YYYY-MM-DD (e.g. 2025-07-15)"
            />

            <Text style={styles.label}>Service Time *</Text>
            <TextInput
              style={styles.input}
              value={serviceTime}
              onChangeText={setServiceTime}
              placeholder="HH:MM (e.g. 14:30)"
            />

            <Text style={styles.label}>Duration (hours)</Text>
            <TextInput
              style={styles.input}
              value={durationHours}
              onChangeText={setDurationHours}
              placeholder="2"
              keyboardType="decimal-pad"
            />

            <Text style={styles.label}>Number of Sessions</Text>
            <TextInput
              style={styles.input}
              value={sessions}
              onChangeText={setSessions}
              placeholder="1"
              keyboardType="number-pad"
            />

            <Text style={styles.label}>Service Address *</Text>
            <TextInput
              style={[styles.input, styles.textArea]}
              value={address}
              onChangeText={setAddress}
              placeholder="Enter full address"
              multiline
              numberOfLines={3}
            />

            <Text style={styles.label}>Emergency Contact *</Text>
            <TextInput
              style={styles.input}
              value={emergencyContact}
              onChangeText={setEmergencyContact}
              placeholder="Phone number"
              keyboardType="phone-pad"
            />

            <Text style={styles.label}>Upload Prescriptions (Optional)</Text>
            <View style={styles.prescriptionButtons}>
              <TouchableOpacity style={styles.uploadButton} onPress={pickImage}>
                <Ionicons name="images-outline" size={20} color="#2E7D32" />
                <Text style={styles.uploadButtonText}>Gallery</Text>
              </TouchableOpacity>
              <TouchableOpacity style={styles.uploadButton} onPress={takePhoto}>
                <Ionicons name="camera-outline" size={20} color="#2E7D32" />
                <Text style={styles.uploadButtonText}>Camera</Text>
              </TouchableOpacity>
            </View>

            {prescriptions.length > 0 && (
              <View style={styles.prescriptionList}>
                {prescriptions.map((_, index) => (
                  <View key={index} style={styles.prescriptionItem}>
                    <Ionicons name="document-text" size={20} color="#2E7D32" />
                    <Text style={styles.prescriptionText}>Prescription {index + 1}</Text>
                    <TouchableOpacity onPress={() => removePrescription(index)}>
                      <Ionicons name="close-circle" size={20} color="#f44336" />
                    </TouchableOpacity>
                  </View>
                ))}
              </View>
            )}

            <Text style={styles.label}>Special Requirements</Text>
            <TextInput
              style={[styles.input, styles.textArea]}
              value={specialRequirements}
              onChangeText={setSpecialRequirements}
              placeholder="Any special requirements?"
              multiline
              numberOfLines={3}
            />
          </View>
        )}

        {step === 3 && (
          <View style={styles.stepContainer}>
            <Text style={styles.stepTitle}>Review & Confirm</Text>

            <View style={styles.reviewCard}>
              <Text style={styles.reviewLabel}>Service</Text>
              <Text style={styles.reviewValue}>{serviceName}</Text>
            </View>

            <View style={styles.reviewCard}>
              <Text style={styles.reviewLabel}>Patient</Text>
              <Text style={styles.reviewValue}>{patientName}, {patientAge}yrs ({patientGender})</Text>
            </View>

            <View style={styles.reviewCard}>
              <Text style={styles.reviewLabel}>Date & Time</Text>
              <Text style={styles.reviewValue}>{serviceDate} at {serviceTime}</Text>
            </View>

            <View style={styles.reviewCard}>
              <Text style={styles.reviewLabel}>Duration</Text>
              <Text style={styles.reviewValue}>{durationHours} hours × {sessions} sessions</Text>
            </View>

            <View style={styles.reviewCard}>
              <Text style={styles.reviewLabel}>Address</Text>
              <Text style={styles.reviewValue}>{address}</Text>
            </View>

            <View style={styles.priceCard}>
              <Text style={styles.priceLabel}>Total Amount</Text>
              <Text style={styles.priceValue}>₹{totalPrice.toLocaleString()}</Text>
            </View>
          </View>
        )}
      </ScrollView>

      <View style={styles.footer}>
        {step > 1 && (
          <TouchableOpacity
            style={styles.secondaryButton}
            onPress={() => setStep(step - 1)}
          >
            <Text style={styles.secondaryButtonText}>Back</Text>
          </TouchableOpacity>
        )}
        <TouchableOpacity
          style={[styles.primaryButton, { flex: step > 1 ? 1 : undefined }]}
          onPress={step === 3 ? handleBooking : handleNext}
          disabled={loading}
        >
          <Text style={styles.primaryButtonText}>
            {loading ? 'Processing...' : step === 3 ? 'Confirm Booking' : 'Next'}
          </Text>
        </TouchableOpacity>
      </View>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f8f9fa',
  },
  header: {
    backgroundColor: '#2E7D32',
    paddingTop: 50,
    paddingBottom: 16,
    paddingHorizontal: 20,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  backButton: {
    padding: 4,
  },
  headerTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#fff',
  },
  placeholder: {
    width: 32,
  },
  progressContainer: {
    flexDirection: 'row',
    backgroundColor: '#fff',
    paddingVertical: 20,
    paddingHorizontal: 40,
    justifyContent: 'center',
    alignItems: 'center',
  },
  progressStep: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  progressCircle: {
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: '#e0e0e0',
    justifyContent: 'center',
    alignItems: 'center',
  },
  progressCircleActive: {
    backgroundColor: '#2E7D32',
  },
  progressText: {
    fontSize: 14,
    fontWeight: 'bold',
    color: '#999',
  },
  progressTextActive: {
    color: '#fff',
  },
  progressLine: {
    width: 40,
    height: 2,
    backgroundColor: '#e0e0e0',
  },
  progressLineActive: {
    backgroundColor: '#2E7D32',
  },
  content: {
    flex: 1,
    paddingHorizontal: 24,
  },
  stepContainer: {
    paddingVertical: 24,
  },
  stepTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#1B5E20',
    marginBottom: 24,
  },
  label: {
    fontSize: 14,
    fontWeight: '600',
    color: '#333',
    marginBottom: 8,
    marginTop: 8,
  },
  input: {
    backgroundColor: '#fff',
    borderWidth: 1,
    borderColor: '#e0e0e0',
    borderRadius: 12,
    padding: 16,
    fontSize: 16,
    color: '#333',
  },
  textArea: {
    height: 100,
    textAlignVertical: 'top',
  },
  genderContainer: {
    flexDirection: 'row',
    gap: 8,
  },
  genderButton: {
    flex: 1,
    paddingVertical: 12,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: '#e0e0e0',
    backgroundColor: '#fff',
    alignItems: 'center',
  },
  genderButtonActive: {
    borderColor: '#2E7D32',
    backgroundColor: '#E8F5E9',
  },
  genderText: {
    fontSize: 14,
    color: '#666',
  },
  genderTextActive: {
    color: '#2E7D32',
    fontWeight: '600',
  },
  prescriptionButtons: {
    flexDirection: 'row',
    gap: 12,
  },
  uploadButton: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
    backgroundColor: '#E8F5E9',
    paddingVertical: 12,
    borderRadius: 12,
  },
  uploadButtonText: {
    fontSize: 14,
    fontWeight: '600',
    color: '#2E7D32',
  },
  prescriptionList: {
    marginTop: 12,
    gap: 8,
  },
  prescriptionItem: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#fff',
    padding: 12,
    borderRadius: 8,
    gap: 12,
  },
  prescriptionText: {
    flex: 1,
    fontSize: 14,
    color: '#333',
  },
  reviewCard: {
    backgroundColor: '#fff',
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
  },
  reviewLabel: {
    fontSize: 12,
    color: '#666',
    marginBottom: 4,
  },
  reviewValue: {
    fontSize: 16,
    color: '#333',
    fontWeight: '500',
  },
  priceCard: {
    backgroundColor: '#E8F5E9',
    padding: 20,
    borderRadius: 12,
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginTop: 12,
  },
  priceLabel: {
    fontSize: 16,
    color: '#1B5E20',
    fontWeight: '600',
  },
  priceValue: {
    fontSize: 24,
    color: '#1B5E20',
    fontWeight: 'bold',
  },
  footer: {
    flexDirection: 'row',
    paddingHorizontal: 24,
    paddingVertical: 16,
    paddingBottom: 24,
    backgroundColor: '#fff',
    gap: 12,
  },
  primaryButton: {
    backgroundColor: '#2E7D32',
    paddingVertical: 16,
    paddingHorizontal: 32,
    borderRadius: 12,
    alignItems: 'center',
    flex: 1,
  },
  primaryButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
  },
  secondaryButton: {
    backgroundColor: '#fff',
    paddingVertical: 16,
    paddingHorizontal: 32,
    borderRadius: 12,
    alignItems: 'center',
    borderWidth: 1,
    borderColor: '#2E7D32',
  },
  secondaryButtonText: {
    color: '#2E7D32',
    fontSize: 16,
    fontWeight: 'bold',
  },
});
