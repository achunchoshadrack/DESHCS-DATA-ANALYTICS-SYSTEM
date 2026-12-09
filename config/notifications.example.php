<?php
// Copy this file to config/notifications.php and enter SMTP credentials.
// For Gmail, use smtp.gmail.com:587 with an app password.
return [
 'smtp_host'=>'smtp.gmail.com',
 'smtp_port'=>587,
 'smtp_encryption'=>'tls', // tls (STARTTLS), ssl, or none
 'smtp_username'=>'your-account@gmail.com',
 'smtp_password'=>'YOUR_APP_PASSWORD',
 'from_email'=>'your-account@gmail.com',
 'from_name'=>'DESHCS Data Analytics',
 'timeout_seconds'=>20,
];
