const int RESET_PIN = 4;
const int U0_RESET_PIN = 2;
const int U1_RESET_PIN = 3;
String command = "";

void setup() {
  pinMode(RESET_PIN, OUTPUT);
  pinMode(U0_RESET_PIN, OUTPUT);
  pinMode(U1_RESET_PIN, OUTPUT);
  digitalWrite(RESET_PIN, LOW);
  digitalWrite(U0_RESET_PIN, LOW);
  digitalWrite(U1_RESET_PIN, LOW);

  Serial.begin(9600);  // Set baud rate
}

void loop() {
  while (Serial.available() > 0) {
    char c = Serial.read();

    // End of command (newline or carriage return)
    if (c == '\n' || c == '\r') {
      command.trim();  // Remove whitespace

      if (command == "all") {
        digitalWrite(RESET_PIN, HIGH);
        digitalWrite(U0_RESET_PIN, HIGH);
        digitalWrite(U1_RESET_PIN, HIGH);
        delay(2000);  // 2 seconds
        digitalWrite(RESET_PIN, LOW);
        digitalWrite(U0_RESET_PIN, LOW);
        digitalWrite(U1_RESET_PIN, LOW);
      }

       if (command == "fpga") {
        digitalWrite(RESET_PIN, HIGH);
        delay(2000);  // 2 seconds
        digitalWrite(RESET_PIN, LOW);
      }

      if (command == "0") {
        digitalWrite(U0_RESET_PIN, HIGH);
        delay(2000);  // 2 seconds
        digitalWrite(U0_RESET_PIN, LOW);
      }
      
      if (command == "1") {
        digitalWrite(U1_RESET_PIN, HIGH);
        delay(2000);  // 2 seconds
        digitalWrite(U1_RESET_PIN, LOW);
      }

      Serial.print("Completed: ");
      Serial.println(command);
      command = "";  // Clear for next command
    } else {
      command += c;  // Add character to command
    }
  }
}
