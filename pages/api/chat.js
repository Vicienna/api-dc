import { Groq } from 'groq-sdk';

const groq = new Groq({
  apiKey: process.env.GROQ_API_KEY,
});

export default async function handler(req, res) {
  // Hanya izinkan method GET
  if (req.method !== 'GET') {
    return res.status(405).json({ error: 'Method tidak diizinkan' });
  }

  // Ambil parameter prompt
  const { prompt } = req.query;

  // Validasi parameter prompt
  if (!prompt) {
    return res.status(400).json({
      error: 'Parameter "prompt" diperlukan' 
    });
  }

  try {
    const chatCompletion = await groq.chat.completions.create({
      messages: [
        {
          role: 'user',
          content: prompt,
        },
      ],
      model: 'llama3-8b-8192', // atau model lain yang tersedia
      temperature: 0.7,
      max_tokens: 1024,
    });

    const response = chatCompletion.choices[0]?.message?.content || 'Tidak ada respons';

    return res.status(200).json({
      success: true,
      data: response,
    });
  } catch (error) {
    console.error('Error:', error);
    return res.status(500).json({
      success: false,
      error: 'Terjadi kesalahan saat memproses permintaan',
      details: error.message,
    });
  }
}
