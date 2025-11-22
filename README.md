# Secure Voting System

## Overview
A secure web-based voting system built with Flask that allows admins to manage elections and candidates, and voters to securely cast votes. Votes are encrypted and stored securely. The system implements role-based access, audit logs, and prevents duplicate voting.

---

## Features
- **Admin Dashboard**: Create, edit, delete elections; manage candidates; view results; view audit trails.
- **Voter Dashboard**: View active elections and cast encrypted votes.
- **Secure Voting**: AES encryption for votes.
- **Role-Based Access Control**: Separate dashboards for admins and voters.
- **Audit Logs**: Logs all important actions (user registration, vote casting, candidate management).
- **Flash Messages**: Inform users about actions and errors.
- **Responsive UI**: Built with Bootstrap 5.

---

## Installation

1. Clone the repository:

```bash
git clone https://github.com/yourusername/secure-voting-system.git
cd secure-voting-system
