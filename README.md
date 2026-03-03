# MS Vocal Tool (Mid/Side Center Processing)

## Install
pip install -r requirements.txt

## Demo
python demo_generate_input.py
python main.py --mode remove -i demo_input.wav -o demo_output_karaoke.wav --atten_db -18

## CLI modes
Vocal remove (karaoke):
python main.py --mode remove -i demo_input.wav -o demo_output_karaoke.wav --atten_db -18

Audacity-like hard center cancel:
python main.py --mode remove --audacity_mode --fullband -i demo_input.wav -o demo_output_karaoke_audacity.wav

Vocal extract (approx center vocal):
python main.py --mode extract -i demo_input.wav -o demo_output_vocal.wav --boost_db 6

## GUI visual tool
python gui_app.py

Features:
- Select input/output audio files
- Visualize input/output waveform
- One-click vocal remove, vocal extract, or Audacity-like hard cancel
- Tune band range / attenuation / boost

## Notes
- Works best when vocals are center-panned (L~R, in-phase).
- Center instruments (kick/snare/bass/lead) may also be reduced.
- Try --atten_db between -12 and -30.
- Default mode attenuates center mainly in 120~7000 Hz to reduce low-end damage.
- Use --fullband for more aggressive but more destructive center processing.
