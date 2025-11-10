#!/usr/bin/env python3
import os
import smtplib
import ssl
import mimetypes
from email.message import EmailMessage

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile

from geometry_msgs.msg import Point
from autoemailserver.srv import NotifyEvent


class AutoEmailServer(Node):
    """
    Service: /notify_event  (autoemailserver/NotifyEvent)
      request:
        - geometry_msgs/Point location
        - int32 event_type  (0 = fire, more can be added)
      response:
        - bool success
        - string message
    """

    def __init__(self):
        super().__init__('auto_email_server')

        # SMTP params (override via YAML or CLI)
        self.declare_parameter('smtp.server', 'smtp.gmail.com')
        self.declare_parameter('smtp.port', 587)               # 587=STARTTLS, 465=SSL
        self.declare_parameter('smtp.use_ssl', False)          # True => SMTP_SSL
        self.declare_parameter('smtp.username', '')
        self.declare_parameter('smtp.password', '')            # or leave empty and use env: SMTP_PASSWORD
        self.declare_parameter('smtp.from', '')                # default: username
        self.declare_parameter('smtp.timeout', 20.0)

        # Read params
        self.smtp_server  = self.get_parameter('smtp.server').value
        self.smtp_port    = int(self.get_parameter('smtp.port').value)
        self.smtp_use_ssl = bool(self.get_parameter('smtp.use_ssl').value)
        self.smtp_user    = self.get_parameter('smtp.username').value
        self.smtp_pass    = (self.get_parameter('smtp.password').value
                              or os.getenv('SMTP_PASSWORD', ''))
        self.smtp_from    = (self.get_parameter('smtp.from').value
                              or self.smtp_user)
        self.smtp_timeout = float(self.get_parameter('smtp.timeout').value)

        # Hardcoded routing: event_type -> recipient & subject prefix
        self.routing = {
            0: {
                'email': 'fire.officer@example.com',
                'subject_prefix': '[ALERT][FIRE]'
            },
            # add more types here, e.g.
            # 1: {'email': 'police.dispatch@example.com', 'subject_prefix': '[ALERT][SECURITY]'},
            # 2: {'email': 'medical.team@example.com', 'subject_prefix': '[ALERT][MEDICAL]'},
        }

        # Create service
        qos = QoSProfile(depth=10)
        self.srv = self.create_service(NotifyEvent,
                                       'notify_event',
                                       self.handle_notify_event,
                                       qos_profile=qos)

        self.get_logger().info(
            f"AutoEmailServer ready: smtp={self.smtp_server}:{self.smtp_port} ssl={self.smtp_use_ssl} "
            f"from={self.smtp_from}. Service: /notify_event"
        )

    # -------- Service handler --------
    def handle_notify_event(self, req: NotifyEvent.Request, res: NotifyEvent.Response):
        # Lookup recipient for event type
        route = self.routing.get(req.event_type)
        if route is None:
            res.success = False
            res.message = f'Unknown event_type: {req.event_type}'
            self.get_logger().warn(res.message)
            return res

        recipient = route['email']
        subject_prefix = route['subject_prefix']

        # Format message body
        loc = req.location
        body = self._format_body(event_type=req.event_type, location=loc)

        # Build email
        msg = EmailMessage()
        msg['From'] = self.smtp_from
        msg['To'] = recipient
        msg['Subject'] = f"{subject_prefix} Event at ({loc.x:.3f}, {loc.y:.3f}, {loc.z:.3f})"

        # Plain text; you can switch to HTML by add_alternative(...)
        msg.set_content(body)

        # Send
        try:
            if self.smtp_use_ssl:
                context = ssl.create_default_context()
                with smtplib.SMTP_SSL(self.smtp_server, self.smtp_port,
                                      context=context, timeout=self.smtp_timeout) as smtp:
                    self._login_if_needed(smtp)
                    smtp.send_message(msg, from_addr=self.smtp_from, to_addrs=[recipient])
            else:
                with smtplib.SMTP(self.smtp_server, self.smtp_port, timeout=self.smtp_timeout) as smtp:
                    smtp.ehlo()
                    smtp.starttls(context=ssl.create_default_context())
                    smtp.ehlo()
                    self._login_if_needed(smtp)
                    smtp.send_message(msg, from_addr=self.smtp_from, to_addrs=[recipient])

            res.success = True
            res.message = f'Email sent to {recipient}'
            self.get_logger().info(res.message)
            return res

        except smtplib.SMTPAuthenticationError as e:
            res.success = False
            res.message = f'Auth failed: {e}'
            self.get_logger().error(res.message)
            return res
        except Exception as e:
            res.success = False
            res.message = f'Error sending email: {e}'
            self.get_logger().exception(res.message)
            return res

    # -------- Helpers --------
    def _format_body(self, event_type: int, location: Point) -> str:
        # Simple templates per event type; expand as needed
        if event_type == 0:
            return (
                "Hi Officer,\n\n"
                f"A fire has been detected at location:\n"
                f"  - x: {location.x:.3f}\n"
                f"  - y: {location.y:.3f}\n"
                f"  - z: {location.z:.3f}\n\n"
                "Please dispatch the nearest team and proceed according to SOP Fire-01.\n\n"
                "Regards,\nAutoEmailServer\n"
            )
        # default/fallback
        return (
            "Hi,\n\n"
            f"An event (type={event_type}) has been detected at location:\n"
            f"  - x: {location.x:.3f}\n"
            f"  - y: {location.y:.3f}\n"
            f"  - z: {location.z:.3f}\n\n"
            "Regards,\nAutoEmailServer\n"
        )

    def _login_if_needed(self, smtp: smtplib.SMTP):
        if self.smtp_user:
            smtp.login(self.smtp_user, self.smtp_pass)


def main():
    rclpy.init()
    node = AutoEmailServer()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
